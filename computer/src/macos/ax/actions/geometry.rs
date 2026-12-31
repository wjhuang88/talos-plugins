//! AX geometry is in global points on both supported 64-bit macOS targets.
use super::{CFType, Element, TCFType};
use accessibility_sys::*;

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Bounds([u64; 4]);

fn pair(value: CFType, expected: AXValueType) -> Option<[f64; 2]> {
    // SAFETY: reject any other object before treating this as an AXValue.
    if value.type_of() != unsafe { AXValueGetTypeID() }
        || ![kAXValueTypeCGPoint, kAXValueTypeCGSize].contains(&expected)
    {
        return None;
    }
    let raw = value.as_CFTypeRef().cast_mut().cast();
    let mut pair = [0.0f64; 2];
    // SAFETY: CGPoint and CGSize each consist of two consecutive CGFloats
    // (doubles on 64-bit Darwin). Check which one was returned before Copy.
    let copied = unsafe {
        AXValueGetType(raw) == expected && AXValueGetValue(raw, expected, pair.as_mut_ptr().cast())
    };
    copied.then_some(pair)
}

impl Element {
    pub(super) fn bounds(&self) -> Option<Bounds> {
        let [x, y] = pair(
            self.attribute(kAXPositionAttribute).ok()?,
            kAXValueTypeCGPoint,
        )?;
        let [width, height] = pair(self.attribute(kAXSizeAttribute).ok()?, kAXValueTypeCGSize)?;
        Bounds::new([x, y, width, height])
    }
}

impl Bounds {
    fn new(values: [f64; 4]) -> Option<Self> {
        if values
            .iter()
            .any(|v| !v.is_finite() || v.abs() > 1_000_000.0)
            || values[2] < 1.0
            || values[3] < 1.0
        {
            return None;
        }
        Some(Self(values.map(f64::to_bits)))
    }

    #[cfg(feature = "macos-visual")]
    pub(super) fn whole(self) -> Option<[i32; 4]> {
        let values = self.0.map(f64::from_bits);
        values
            .iter()
            .all(|v| v.fract() == 0.0)
            .then(|| values.map(|v| v as i32))
    }

    pub(super) fn center_in(self, parent: Self) -> Option<(f32, f32)> {
        let [x, y, w, h] = self.0.map(f64::from_bits);
        let [px, py, pw, ph] = parent.0.map(f64::from_bits);
        (x >= px && y >= py && x + w <= px + pw && y + h <= py + ph)
            .then_some(((x + w / 2.0) as f32, (y + h / 2.0) as f32))
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use core_foundation::string::CFString;

    #[test]
    fn require_typed_point_and_size_values() {
        assert!(pair(CFString::new("point").as_CFType(), kAXValueTypeCGPoint).is_none());
        for kind in [kAXValueTypeCGPoint, kAXValueTypeCGSize] {
            let expected = [88.5f64, 32.0];
            // SAFETY: both selected types are two consecutive 64-bit CGFloats.
            let raw = unsafe { AXValueCreate(kind, expected.as_ptr().cast()) };
            assert!(!raw.is_null());
            let value = unsafe { CFType::wrap_under_create_rule(raw.cast()) };
            assert_eq!(pair(value.clone(), kind), Some(expected));
            assert!(pair(value.clone(), kAXValueTypeCGRect).is_none());
            let wrong = if kind == kAXValueTypeCGPoint {
                kAXValueTypeCGSize
            } else {
                kAXValueTypeCGPoint
            };
            assert!(pair(value, wrong).is_none());
        }
    }

    #[test]
    fn require_finite_geometry_and_full_containment() {
        let window = Bounds::new([-100.0, -55.0, 200.0, 100.0]).unwrap();
        let field = Bounds::new([-12.0, -43.0, 65.0, 21.0]).unwrap();
        assert_eq!(field.center_in(window), Some((20.5, -32.5)));
        for values in [
            [-101.0, 0.0, 10.0, 20.0],
            [0.0, -60.0, 10.0, 15.0],
            [10.0, 0.0, 91.0, 2.0],
            [0.0, 35.0, 10.0, 11.0],
        ] {
            assert!(Bounds::new(values).unwrap().center_in(window).is_none());
        }
        for value in [0.0, 0.01, -2.0, f64::NAN, f64::INFINITY, 1_000_001.0] {
            assert!(Bounds::new([0.0, 0.0, value, 10.0]).is_none());
            assert!(Bounds::new([0.0, 0.0, 10.0, value]).is_none());
        }
    }
}
