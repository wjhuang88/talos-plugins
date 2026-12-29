//! Win32 boundary for the selected process, desktop and COM worker.
use std::{
    mem::{size_of, size_of_val},
    os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle},
    ptr::{null, null_mut},
};
use windows_sys::Win32::{
    Foundation::{HANDLE, HWND, WAIT_TIMEOUT},
    Security::{
        EqualSid, GetTokenInformation, IsValidSid, SECURITY_MAX_SID_SIZE, SID_AND_ATTRIBUTES,
        TOKEN_INFORMATION_CLASS, TOKEN_QUERY, TokenIntegrityLevel, TokenUIAccess, TokenUser,
    },
    System::{
        Com::{COINIT_MULTITHREADED, CoInitializeEx, CoUninitialize},
        RemoteDesktop::{
            ProcessIdToSessionId, WTS_CURRENT_SERVER_HANDLE, WTS_SESSIONSTATE_UNLOCK, WTSActive,
            WTSFreeMemory, WTSINFOEXW, WTSQuerySessionInformationW, WTSSessionInfoEx,
        },
        StationsAndDesktops::{
            CloseDesktop, DESKTOP_READOBJECTS, GetThreadDesktop, GetUserObjectInformationW, HDESK,
            OpenInputDesktop, UOI_NAME,
        },
        Threading::{
            GetCurrentProcess, GetCurrentThreadId, OpenProcess, OpenProcessToken,
            PROCESS_QUERY_LIMITED_INFORMATION, PROCESS_SYNCHRONIZE, WaitForSingleObject,
        },
    },
    UI::WindowsAndMessaging::{
        EnumWindows, GA_PARENT, GA_ROOT, GetAncestor, GetClassNameW, GetWindowThreadProcessId,
        IsWindowVisible,
    },
};

pub(crate) struct Apartment(std::marker::PhantomData<std::rc::Rc<()>>);

impl Apartment {
    pub(crate) fn enter() -> Option<Self> {
        // SAFETY: null reserved argument. Balance both S_OK and S_FALSE on this thread.
        let result = unsafe { CoInitializeEx(null(), COINIT_MULTITHREADED as u32) };
        (result >= 0).then(|| Self(std::marker::PhantomData))
    }
}

impl Drop for Apartment {
    fn drop(&mut self) {
        // SAFETY: this non-Send guard owns exactly one successful initialization.
        unsafe { CoUninitialize() }
    }
}

fn query_token(process: HANDLE) -> Option<OwnedHandle> {
    let mut handle = null_mut();
    // SAFETY: caller supplies a live process handle or current-process pseudo-handle.
    // On success OpenProcessToken transfers one closable handle.
    unsafe {
        (OpenProcessToken(process, TOKEN_QUERY, &mut handle) != 0 && !handle.is_null())
            .then(|| OwnedHandle::from_raw_handle(handle))
    }
}

fn ordinary_token(token: &OwnedHandle) -> bool {
    let mut access = 1u32;
    let mut size = 0;
    // SAFETY: TokenUIAccess writes one DWORD into this sized buffer.
    unsafe {
        GetTokenInformation(
            token.as_raw_handle(),
            TokenUIAccess,
            (&raw mut access).cast(),
            size_of_val(&access) as u32,
            &mut size,
        ) != 0
            && size as usize == size_of_val(&access)
            && access == 0
    }
}

fn same_sid(left: &OwnedHandle, right: &OwnedHandle, class: TOKEN_INFORMATION_CLASS) -> bool {
    // TOKEN_USER and TOKEN_MANDATORY_LABEL both start with SID_AND_ATTRIBUTES,
    // followed by space for the inline SID. Keep each buffer stationary until comparison.
    #[repr(C)]
    struct Buffer {
        record: SID_AND_ATTRIBUTES,
        storage: [u8; SECURITY_MAX_SID_SIZE as usize],
    }
    let blank = || Buffer {
        record: SID_AND_ATTRIBUTES::default(),
        storage: [0; SECURITY_MAX_SID_SIZE as usize],
    };
    let (mut a, mut b) = (blank(), blank());
    let read = |token: &OwnedHandle, buffer: &mut Buffer| {
        let mut size = 0;
        // SAFETY: the class is fixed by the two internal calls below. On success
        // Win32 returns a self-contained token record with a pointer to its own SID.
        unsafe {
            GetTokenInformation(
                token.as_raw_handle(),
                class,
                (buffer as *mut Buffer).cast(),
                size_of::<Buffer>() as u32,
                &mut size,
            ) != 0
                && size as usize >= size_of::<SID_AND_ATTRIBUTES>()
                && !buffer.record.Sid.is_null()
                && IsValidSid(buffer.record.Sid) != 0
        }
    };
    // SAFETY: both checked records remain alive and unmoved until EqualSid returns.
    read(left, &mut a)
        && read(right, &mut b)
        && unsafe { EqualSid(a.record.Sid, b.record.Sid) != 0 }
}

fn same_identity(process: HANDLE) -> bool {
    // SAFETY: GetCurrentProcess returns a borrowed pseudo-handle, never closed here.
    let Some(own) = query_token(unsafe { GetCurrentProcess() }) else {
        return false;
    };
    let Some(app) = query_token(process) else {
        return false;
    };
    ordinary_token(&own)
        && ordinary_token(&app)
        && same_sid(&own, &app, TokenUser)
        && same_sid(&own, &app, TokenIntegrityLevel)
}

// A connected session can remain WTSActive while the workstation is locked.
fn unlocked(record: &WTSINFOEXW, session: u32) -> bool {
    if session == 0 || record.Level != 1 {
        return false;
    }
    // SAFETY: level 1 selects this member of the Windows session data union.
    let info = unsafe { &record.Data.WTSInfoExLevel1 };
    info.SessionId == session
        && info.SessionState == WTSActive
        && info.SessionFlags == WTS_SESSIONSTATE_UNLOCK as i32
}

fn unlocked_session(pid: u32) -> bool {
    let (mut own, mut selected) = (0, 0);
    let mut state = null_mut();
    let mut size = 0;
    // SAFETY: WTSSessionInfoEx supplies a WTSINFOEXW on success. Check length and
    // alignment before borrowing the record and free it before returning.
    unsafe {
        if ProcessIdToSessionId(pid, &mut selected) == 0
            || ProcessIdToSessionId(std::process::id(), &mut own) == 0
            || own == 0
            || own != selected
            || WTSQuerySessionInformationW(
                WTS_CURRENT_SERVER_HANDLE,
                selected,
                WTSSessionInfoEx,
                &mut state,
                &mut size,
            ) == 0
            || state.is_null()
        {
            return false;
        }
        let record = state.cast::<WTSINFOEXW>();
        let ready = size as usize >= size_of::<WTSINFOEXW>()
            && record.is_aligned()
            && unlocked(&*record, selected);
        WTSFreeMemory(state.cast());
        ready
    }
}

fn default_name(name: &[u16]) -> bool {
    String::from_utf16(name).is_ok_and(|s| s.eq_ignore_ascii_case("Default\0"))
}

fn default_desktop(desktop: HDESK) -> bool {
    let mut name = [0u16; 64];
    let mut size = 0;
    // SAFETY: UOI_NAME receives a bounded writable UTF-16 buffer, length in bytes.
    !desktop.is_null()
        && unsafe {
            GetUserObjectInformationW(
                desktop,
                UOI_NAME,
                name.as_mut_ptr().cast(),
                size_of_val(&name) as u32,
                &mut size,
            ) != 0
        }
        && size == 16
        && default_name(&name[..8])
}

fn interactive() -> bool {
    // SAFETY: query the existing input desktop without switching or creating one.
    // GetThreadDesktop is borrowed. Only the locally opened input handle is closed.
    unsafe {
        let desktop = OpenInputDesktop(0, 0, DESKTOP_READOBJECTS);
        if desktop.is_null() {
            return false;
        }
        let active =
            default_desktop(desktop) && default_desktop(GetThreadDesktop(GetCurrentThreadId()));
        CloseDesktop(desktop);
        active
    }
}

pub(crate) struct Process {
    pid: u32,
    handle: OwnedHandle,
}

impl Process {
    pub(crate) fn bind(pid: u32) -> Option<Self> {
        // SAFETY: OpenProcess returns null or a fresh, non-inheritable handle.
        let handle = unsafe {
            let raw = OpenProcess(
                PROCESS_QUERY_LIMITED_INFORMATION | PROCESS_SYNCHRONIZE,
                0,
                pid,
            );
            if raw.is_null() {
                return None;
            }
            OwnedHandle::from_raw_handle(raw)
        };
        let process = Self { pid, handle };
        process.live().then_some(process)
    }

    fn live(&self) -> bool {
        // SAFETY: the owned process handle has SYNCHRONIZE. Never block the worker.
        unsafe { WaitForSingleObject(self.handle.as_raw_handle(), 0) == WAIT_TIMEOUT }
    }

    pub(crate) fn authorized(&self) -> bool {
        self.live()
            && unlocked_session(self.pid)
            && same_identity(self.handle.as_raw_handle())
            && interactive()
            && self.live()
    }
}

pub(super) const WINDOW_LIMIT: usize = 165;

pub(super) fn form_class(hwnd: isize) -> bool {
    let mut name = [0u16; 256];
    // SAFETY: USER32 validates the HWND and writes at most name.len() UTF-16 units.
    let len = unsafe { GetClassNameW(hwnd as HWND, name.as_mut_ptr(), name.len() as i32) };
    const PREFIX: &str = "WindowsForms";
    len > PREFIX.len() as i32
        && name
            .iter()
            .copied()
            .take(PREFIX.len())
            .eq(PREFIX.encode_utf16())
}

struct Forms {
    pid: u32,
    handles: [isize; WINDOW_LIMIT],
    count: usize,
}

impl Forms {
    fn push(&mut self, hwnd: isize) -> bool {
        let Some(slot) = self.handles.get_mut(self.count) else {
            return false;
        };
        *slot = hwnd;
        self.count += 1;
        true
    }
}

/// Restrict supplemental UIA predicates to WinForms HWNDs of the selected PID.
pub(super) fn form_handles(pid: u32) -> Option<Vec<isize>> {
    unsafe extern "system" fn collect(hwnd: HWND, data: isize) -> i32 {
        // SAFETY: EnumWindows calls synchronously with the unique pointer below.
        // No allocation, provider calls or unchecked indexing inside the callback.
        let forms = unsafe { &mut *(data as *mut Forms) };
        let mut owner = 0;
        // SAFETY: USER32 checks the borrowed HWND. The PID output is one DWORD.
        let selected = unsafe {
            GetWindowThreadProcessId(hwnd, &mut owner) != 0
                && owner == forms.pid
                && IsWindowVisible(hwnd) != 0
        };
        i32::from(!selected || !form_class(hwnd as isize) || forms.push(hwnd as isize))
    }
    let mut forms = Forms {
        pid,
        handles: [0; WINDOW_LIMIT],
        count: 0,
    };
    // SAFETY: the callback receives a private stack buffer for this call only.
    // Both enumeration failure and callback overflow invalidate the full inventory.
    if pid == 0 || unsafe { EnumWindows(Some(collect), (&raw mut forms) as isize) } == 0 {
        return None;
    }
    Some(forms.handles.get(..forms.count)?.to_vec())
}

pub(super) fn owned_form_child(parent: isize, child: isize, pid: u32) -> bool {
    owned_child(parent, child, pid) && form_class(parent) && form_class(child)
}

pub(super) fn owned_child(parent: isize, child: isize, pid: u32) -> bool {
    let (parent, child) = (parent as HWND, child as HWND);
    let (mut a, mut b) = (0, 0);
    // SAFETY: no HWND is dereferenced. Both PID outputs are local DWORDs.
    unsafe {
        let thread = GetWindowThreadProcessId(parent, &mut a);
        thread != 0
            && pid != 0
            && a == pid
            && GetWindowThreadProcessId(child, &mut b) == thread
            && b == pid
            && GetAncestor(child, GA_PARENT) == parent
            && GetAncestor(child, GA_ROOT) == parent
            && IsWindowVisible(child) != 0
    }
}

pub(super) fn owned_window(hwnd: isize, pid: u32) -> bool {
    let hwnd = hwnd as HWND;
    let mut owner = 0;
    // SAFETY: HWNDs are opaque handles checked by USER32. No pointers are
    // dereferenced here. A destroyed or reparented HWND fails the checks.
    unsafe {
        let thread = GetWindowThreadProcessId(hwnd, &mut owner);
        thread != 0
            && owner == pid
            && GetAncestor(hwnd, GA_ROOT) == hwnd
            && IsWindowVisible(hwnd) != 0
            && default_desktop(GetThreadDesktop(thread))
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn supplemental_handles_reject_overflow_and_invalid_owners() {
        let mut forms = Forms {
            pid: 10,
            handles: [0; WINDOW_LIMIT],
            count: 0,
        };
        for handle in 1..=WINDOW_LIMIT {
            assert!(forms.push(handle as isize));
        }
        assert!(!forms.push(1));
        assert_eq!(forms.count, WINDOW_LIMIT);
        assert_eq!(forms.handles.last(), Some(&(WINDOW_LIMIT as isize)));
        assert!(form_handles(0).is_none());
        assert!(!owned_form_child(0, 0, 0));
    }

    #[test]
    fn only_the_selected_active_and_explicitly_unlocked_session_is_eligible() {
        use windows_sys::Win32::System::RemoteDesktop::{
            WTS_SESSIONSTATE_LOCK, WTS_SESSIONSTATE_UNKNOWN, WTSDisconnected, WTSINFOEX_LEVEL_W,
            WTSINFOEX_LEVEL1_W,
        };
        let record = |id, state, flags| WTSINFOEXW {
            Level: 1,
            Data: WTSINFOEX_LEVEL_W {
                WTSInfoExLevel1: WTSINFOEX_LEVEL1_W {
                    SessionId: id,
                    SessionState: state,
                    SessionFlags: flags as i32,
                    ..Default::default()
                },
            },
        };
        let mut active = record(5, WTSActive, WTS_SESSIONSTATE_UNLOCK);
        assert!(unlocked(&active, 5));
        assert!(!unlocked(&active, 4));
        active.Level = 2;
        assert!(!unlocked(&active, 5));
        assert!(!unlocked(&record(0, WTSActive, WTS_SESSIONSTATE_UNLOCK), 0));
        assert!(!unlocked(
            &record(5, WTSDisconnected, WTS_SESSIONSTATE_UNLOCK),
            5
        ));
        for flags in [WTS_SESSIONSTATE_LOCK, WTS_SESSIONSTATE_UNKNOWN, 2] {
            assert!(!unlocked(&record(5, WTSActive, flags), 5));
        }
    }

    #[test]
    fn local_process_and_token_checks_do_not_use_a_desktop() {
        let process = Process::bind(std::process::id()).expect("bind self");
        assert!(process.live());
        assert!(same_identity(process.handle.as_raw_handle()));
        assert!(Process::bind(0).is_none());
        assert!(default_name(
            &"DEFAULT\0".encode_utf16().collect::<Vec<_>>()
        ));
        for name in ["Default", "Default\0x", "Winlogon\0", "DefaultX\0"] {
            assert!(!default_name(&name.encode_utf16().collect::<Vec<_>>()));
        }
    }

    #[test]
    fn balance_nested_com_apartments_on_a_worker() {
        std::thread::spawn(|| {
            let a = Apartment::enter().expect("MTA");
            let b = Apartment::enter().expect("same MTA");
            drop(b);
            drop(a);
            assert!(Apartment::enter().is_some());
        })
        .join()
        .unwrap();
    }
}
