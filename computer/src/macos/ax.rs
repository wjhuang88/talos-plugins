//! Core Foundation ownership, AX type checks and the Darwin process identity.
#[cfg(feature = "macos-actions")]
mod actions;
use accessibility_sys::*;
use core_foundation::{
    array::CFArray,
    base::{CFType, TCFType},
    boolean::CFBoolean,
    dictionary::{CFDictionary, CFDictionaryRef},
    number::CFNumber,
    string::CFString,
};
use std::{mem::MaybeUninit, ptr::null};

#[derive(Clone, Copy, PartialEq, Eq)]
pub(super) struct Process {
    pub(super) pid: i32,
    uid: u32,
    start: (u64, u64),
}

impl Process {
    pub(super) fn bind(pid: u32) -> Option<Self> {
        let mut info = MaybeUninit::<libc::proc_bsdinfo>::zeroed();
        let size = std::mem::size_of::<libc::proc_bsdinfo>() as i32;
        // SAFETY: the flavor, buffer type and size agree. Only use a full record.
        let info = unsafe {
            if libc::proc_pidinfo(
                pid as i32,
                libc::PROC_PIDTBSDINFO,
                0,
                info.as_mut_ptr().cast(),
                size,
            ) != size
            {
                return None;
            }
            info.assume_init()
        };
        let uid = rustix::process::getuid().as_raw();
        if info.pbi_pid != pid
            || info.pbi_status == libc::SZOMB
            || info.pbi_start_tvsec == 0
            || [
                info.pbi_ruid,
                info.pbi_uid,
                info.pbi_svuid,
                rustix::process::geteuid().as_raw(),
            ] != [uid; 4]
        {
            return None;
        }
        Some(Self {
            pid: pid as i32,
            uid,
            start: (info.pbi_start_tvsec, info.pbi_start_tvusec),
        })
    }

    pub(super) fn live(self) -> bool {
        console_session_live() && Self::bind(self.pid as u32) == Some(self)
    }
}

#[link(name = "CoreGraphics", kind = "framework")]
unsafe extern "C" {
    fn CGSessionCopyCurrentDictionary() -> CFDictionaryRef;
}

fn active_console(session: &CFDictionary, uid: u32) -> bool {
    let property = |name: &str| {
        let key = CFString::new(name);
        let raw = *session.find(key.as_CFTypeRef())?;
        // SAFETY: CoreGraphics session dictionaries contain borrowed CF values.
        // Retain the value before the dictionary can be released.
        (!raw.is_null()).then(|| unsafe { CFType::wrap_under_get_rule(raw) })
    };
    // CGSession.h defines the first two keys with a double S in their string values.
    let user = property("kCGSSessionUserIDKey")
        .and_then(|v| v.downcast_into::<CFNumber>())
        .and_then(|number| number.to_i64());
    let flag = |name: &str| property(name)?.downcast_into::<CFBoolean>().map(bool::from);
    user == Some(i64::from(uid))
        && flag("kCGSSessionOnConsoleKey") == Some(true)
        && flag("kCGSessionLoginDoneKey") == Some(true)
        // This supplementary key may be absent when unlocked. Never interpret
        // an unexpected type as an unlocked indication.
        && property("CGSSessionScreenIsLocked").is_none_or(|value| {
            value.downcast_into::<CFBoolean>().is_some_and(|v| !bool::from(v))
        })
}

pub(crate) fn console_session_live() -> bool {
    use std::os::unix::fs::MetadataExt;
    let uid = rustix::process::getuid().as_raw();
    if uid == 0 || !std::fs::metadata("/dev/console").is_ok_and(|device| device.uid() == uid) {
        return false;
    }
    // SAFETY: Copy transfers a retained dictionary, or null outside a GUI session.
    let raw = unsafe { CGSessionCopyCurrentDictionary() };
    if raw.is_null() {
        return false;
    }
    let session = unsafe { CFDictionary::wrap_under_create_rule(raw) };
    active_console(&session, uid)
}

/// Check the responsible process's AX grant without requesting a prompt.
pub fn trusted() -> bool {
    // SAFETY: no arguments. This read-only query cannot request an AX prompt.
    unsafe { AXIsProcessTrusted() }
}

/// A retained, type-checked accessibility element.
#[derive(Clone, PartialEq)]
pub struct Element(CFType);

impl Element {
    fn checked(value: CFType) -> Option<Self> {
        // SAFETY: the framework exposes a process-wide type identifier.
        if value.type_of() != unsafe { AXUIElementGetTypeID() } {
            return None;
        }
        let element = Self(value);
        // SAFETY: checked retained AX element. Limit calls to this provider.
        (unsafe { AXUIElementSetMessagingTimeout(element.raw(), 2.0) } == kAXErrorSuccess)
            .then_some(element)
    }

    fn raw(&self) -> AXUIElementRef {
        self.0.as_CFTypeRef().cast_mut().cast()
    }

    pub(crate) fn application(pid: i32) -> Option<Self> {
        // SAFETY: a successful Create transfers one CF reference.
        let raw = unsafe { AXUIElementCreateApplication(pid) };
        if raw.is_null() {
            return None;
        }
        Self::checked(unsafe { CFType::wrap_under_create_rule(raw.cast()) })
    }

    pub(super) fn pid(&self) -> Option<i32> {
        let mut pid = 0;
        // SAFETY: valid retained AX element and writable PID.
        (unsafe { AXUIElementGetPid(self.raw(), &mut pid) } == kAXErrorSuccess && pid > 0)
            .then_some(pid)
    }

    fn attribute(&self, key: &str) -> Result<CFType, AXError> {
        let key = CFString::new(key);
        let mut result = null();
        // SAFETY: the AX element and CF key remain live during the call.
        let status = unsafe {
            AXUIElementCopyAttributeValue(self.raw(), key.as_concrete_TypeRef(), &mut result)
        };
        if status != kAXErrorSuccess || result.is_null() {
            return Err(status);
        }
        // SAFETY: successful Copy transfers one non-null CF reference.
        Ok(unsafe { CFType::wrap_under_create_rule(result) })
    }

    pub(super) fn elements(&self, key: &str, limit: usize) -> Option<Vec<Element>> {
        let array = self.attribute(key).ok()?.downcast_into::<CFArray>()?;
        let count = usize::try_from(array.len()).ok()?;
        if count > limit {
            return None;
        }
        let mut elements = Vec::with_capacity(count);
        for raw in array.get_all_values() {
            if raw.is_null() {
                return None;
            }
            // SAFETY: AX arrays contain CF values borrowed from the live array.
            // Retain individually and check each type before any AX operation.
            let element = Self::checked(unsafe { CFType::wrap_under_get_rule(raw) })?;
            if elements.contains(&element) {
                return None;
            }
            elements.push(element);
        }
        Some(elements)
    }

    pub(super) fn matches(&self, key: &str, expected: &str) -> Option<bool> {
        let value = self.attribute(key).ok()?.downcast_into::<CFString>()?;
        Some(value == CFString::new(expected))
    }

    pub(crate) fn fixture_title(&self, title: &str) -> bool {
        self.matches(kAXTitleAttribute, title) == Some(true)
    }

    pub(super) fn editable(&self, pid: i32, window: &Self) -> Option<bool> {
        if self.pid()? != pid || !self.matches(kAXRoleAttribute, kAXTextFieldRole)? {
            return Some(false);
        }
        if !ordinary_subrole(self.attribute(kAXSubroleAttribute))? {
            return Some(false);
        }
        if !bool::from(
            self.attribute(kAXEnabledAttribute)
                .ok()?
                .downcast_into::<CFBoolean>()?,
        ) || Self::checked(self.attribute(kAXWindowAttribute).ok()?)? != *window
            || Self::checked(self.attribute(kAXParentAttribute).ok()?)? != *window
        {
            return Some(false);
        }
        let key = CFString::new(kAXValueAttribute);
        let mut writable = 0;
        // SAFETY: valid AX element, retained CF key and one writable Boolean byte.
        let result = unsafe {
            AXUIElementIsAttributeSettable(self.raw(), key.as_concrete_TypeRef(), &mut writable)
        };
        (result == kAXErrorSuccess).then_some(writable == 1)
    }

    pub(super) fn set_value(&self, text: &str, allowed: impl Fn() -> bool) -> crate::WriteOutcome {
        let key = CFString::new(kAXValueAttribute);
        let value = CFString::new(text);
        if !allowed() {
            return crate::WriteOutcome::Refused;
        }
        // SAFETY: the key, value and receiver are retained throughout the call.
        // Never retry or infer that a failed return means no mutation.
        let result = unsafe {
            AXUIElementSetAttributeValue(
                self.raw(),
                key.as_concrete_TypeRef(),
                value.as_CFTypeRef(),
            )
        };
        if result == kAXErrorSuccess && allowed() {
            crate::WriteOutcome::Completed
        } else {
            crate::WriteOutcome::Indeterminate
        }
    }
}

fn ordinary_subrole(value: Result<CFType, AXError>) -> Option<bool> {
    match value {
        Ok(value) => {
            Some(value.downcast_into::<CFString>()? != CFString::new(kAXSecureTextFieldSubrole))
        }
        Err(code) if code == kAXErrorNoValue || code == kAXErrorAttributeUnsupported => Some(true),
        Err(_) => None,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn require_an_active_login_and_reject_lock_indications() {
        let yes = CFBoolean::true_value().as_CFType();
        let no = CFBoolean::false_value().as_CFType();
        let id = CFNumber::from(501i64).as_CFType();
        let mut pairs = vec![
            (CFString::new("kCGSSessionUserIDKey"), id.clone()),
            (CFString::new("kCGSSessionOnConsoleKey"), yes.clone()),
        ];
        let active = |pairs: &[(CFString, CFType)], uid| {
            active_console(&CFDictionary::from_CFType_pairs(pairs).into_untyped(), uid)
        };
        assert!(!active(&pairs, 501));
        pairs.push((CFString::new("kCGSessionLoginDoneKey"), yes.clone()));
        assert!(active(&pairs, 501));
        assert!(!active(&pairs, 502));
        for (value, expected) in [(no, true), (yes, false), (id, false)] {
            pairs.push((CFString::new("CGSSessionScreenIsLocked"), value));
            assert_eq!(active(&pairs, 501), expected);
            pairs.pop();
        }
    }

    #[test]
    fn reject_wrong_types_secure_fields_and_failed_ax_reads_without_a_desktop() {
        let field = CFString::new(kAXSecureTextFieldSubrole).as_CFType();
        let flag = CFBoolean::true_value().as_CFType();
        assert!(Element::checked(field.clone()).is_none());
        assert!(Element::checked(flag.clone()).is_none());
        assert_eq!(ordinary_subrole(Ok(field)), Some(false));
        assert_eq!(ordinary_subrole(Ok(flag)), None);
        assert_eq!(ordinary_subrole(Err(kAXErrorNoValue)), Some(true));
        assert_eq!(
            ordinary_subrole(Err(kAXErrorAttributeUnsupported)),
            Some(true)
        );
        assert_eq!(ordinary_subrole(Err(kAXErrorAPIDisabled)), None);
        assert_eq!(ordinary_subrole(Err(kAXErrorCannotComplete)), None);
        assert!(Process::bind(std::process::id()).is_some());
    }
}
