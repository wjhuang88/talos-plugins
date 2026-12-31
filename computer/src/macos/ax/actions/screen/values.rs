//! Do not fetch a text field's AXValue or AXSelectedText, even for
//! confirmation. Use only its UTF-16 length and collapsed selection.
use super::*;
use crate::domain::session::actions::pixels::scroll::Range;
use core_foundation::number::CFNumber;

fn integer(value: CFType) -> Option<i32> {
    let n = value.downcast_into::<CFNumber>()?;
    let length = n.to_i32()?;
    (length >= 0 && n.to_f64()? == f64::from(length)).then_some(length)
}

fn selection(value: CFType) -> Option<(i32, i32)> {
    // SAFETY: Validate the CF type and embedded AXValue tag before
    // copying the retained value into a correctly sized CFRange.
    if value.type_of() != unsafe { AXValueGetTypeID() } {
        return None;
    }
    let raw = value.as_CFTypeRef().cast_mut().cast();
    let mut range = CFRange::init(0, 0);
    let ok = unsafe {
        AXValueGetType(raw) == kAXValueTypeCFRange
            && AXValueGetValue(
                raw,
                kAXValueTypeCFRange,
                std::ptr::from_mut(&mut range).cast(),
            )
    };
    if !ok || range.location < 0 || range.length < 0 {
        return None;
    }
    Some((
        range.location.try_into().ok()?,
        range.length.try_into().ok()?,
    ))
}

pub(super) fn writable(element: &Element, key: &str) -> bool {
    let name = CFString::new(key);
    let mut flag = 0;
    // SAFETY: checked receiver and retained key, writable Boolean byte.
    let status = unsafe {
        AXUIElementIsAttributeSettable(element.raw(), name.as_concrete_TypeRef(), &mut flag)
    };
    status == kAXErrorSuccess && flag == 1
}

pub(super) fn set(
    element: &Element,
    key: &str,
    value: CFType,
    ready: impl FnOnce() -> bool,
) -> WriteOutcome {
    let name = CFString::new(key);
    if !ready() {
        return WriteOutcome::Refused;
    }
    // SAFETY: receiver, key and value are retained across the call.
    // Even a failed return may follow a write. The caller verifies success.
    let status = unsafe {
        AXUIElementSetAttributeValue(
            element.raw(),
            name.as_concrete_TypeRef(),
            value.as_CFTypeRef(),
        )
    };
    if status == kAXErrorSuccess {
        WriteOutcome::Completed
    } else {
        WriteOutcome::Indeterminate
    }
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) struct Cursor {
    at: i32,
    length: i32,
}

impl Cursor {
    pub(super) fn read(element: &Element) -> Option<Self> {
        if !element.flag(kAXFocusedAttribute)? || !writable(element, kAXSelectedTextAttribute) {
            return None;
        }
        let (at, 0) = selection(element.attribute(kAXSelectedTextRangeAttribute).ok()?)? else {
            return None;
        };
        match element.attribute(kAXSelectedTextRangesAttribute) {
            Ok(value) => {
                let ranges = value.downcast_into::<CFArray>()?;
                if ranges.len() != 1 {
                    return None;
                }
                let raw = ranges.get_all_values()[0];
                if raw.is_null() {
                    return None;
                }
                // SAFETY: the single CF value is borrowed from the retained array.
                if selection(unsafe { CFType::wrap_under_get_rule(raw) })? != (at, 0) {
                    return None;
                }
            }
            Err(code) if code == kAXErrorAttributeUnsupported => (),
            Err(_) => return None,
        }
        let length = integer(element.attribute(kAXNumberOfCharactersAttribute).ok()?)?;
        (at <= length).then_some(Self { at, length })
    }

    pub(super) fn after(self, text: &str) -> Option<Self> {
        let units = i32::try_from(text.encode_utf16().count()).ok()?;
        Some(Self {
            at: self.at.checked_add(units)?,
            length: self.length.checked_add(units)?,
        })
    }
}

#[derive(Clone, Copy, PartialEq)]
pub(super) struct Scroll {
    horizontal: bool,
    range: Range,
}

impl Scroll {
    pub(super) fn read(element: &Element) -> Option<Self> {
        // Only a positively identified non-editable scroll bar exposes
        // numeric values here. Do not infer a step from a page or range.
        if !element.matches(kAXRoleAttribute, kAXScrollBarRole)?
            || !plain(element.attribute(kAXSubroleAttribute))?
            || !element.flag(kAXEnabledAttribute)?
            || !writable(element, kAXValueAttribute)
        {
            return None;
        }
        let orientation = element
            .attribute(kAXOrientationAttribute)
            .ok()?
            .downcast_into::<CFString>()?;
        let horizontal = orientation == CFString::new(kAXHorizontalOrientationValue);
        if !horizontal && orientation != CFString::new(kAXVerticalOrientationValue) {
            return None;
        }
        let number = |name| {
            element
                .attribute(name)
                .ok()?
                .downcast_into::<CFNumber>()?
                .to_f64()
        };
        let range = Range {
            min: number(kAXMinValueAttribute)?,
            max: number(kAXMaxValueAttribute)?,
            step: number(kAXValueIncrementAttribute)?,
            now: number(kAXValueAttribute)?,
        };
        (range.valid() && element.matches(kAXRoleAttribute, kAXScrollBarRole)?)
            .then_some(Self { horizontal, range })
    }

    pub(super) fn after(self, h: i16, v: i16) -> Option<Self> {
        Some(Self {
            range: self.range.after(self.horizontal, h, v)?,
            ..self
        })
    }

    pub(super) fn value(self) -> CFType {
        CFNumber::from(self.range.now).as_CFType()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn require_well_typed_range_and_nonnegative_character_count() {
        assert_eq!(integer(CFNumber::from(42).as_CFType()), Some(42));
        for value in [
            CFNumber::from(0.5).as_CFType(),
            CFNumber::from(-1).as_CFType(),
            CFNumber::from(i64::MAX).as_CFType(),
            CFBoolean::true_value().as_CFType(),
        ] {
            assert!(integer(value.clone()).is_none() && selection(value).is_none());
        }
        for (at, length, expected) in [
            (0, 0, Some((0, 0))),
            (1, 2, Some((1, 2))),
            (-1, 0, None),
            (0, -1, None),
            (isize::MAX, 0, None),
        ] {
            let pair = CFRange::init(at, length);
            // SAFETY: the range and AX tag have the same type.
            let raw =
                unsafe { AXValueCreate(kAXValueTypeCFRange, std::ptr::from_ref(&pair).cast()) };
            assert!(!raw.is_null());
            let v = unsafe { CFType::wrap_under_create_rule(raw.cast()) };
            assert_eq!(selection(v), expected);
        }
    }

    #[test]
    fn text_receipt_counts_utf16_not_bytes_or_scalars() {
        let new = Cursor { at: 1, length: 2 }.after("中🦀").unwrap();
        assert_eq!((new.at, new.length), (4, 5));
        assert!(
            Cursor {
                at: 0,
                length: i32::MAX
            }
            .after("x")
            .is_none()
        );
    }
}
