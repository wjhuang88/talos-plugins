use std::{error::Error, process::ExitCode};
use uiautomation::{UIAutomation, UIElement, patterns::UIValuePattern, types::ControlType};
use windows_sys::Win32::UI::WindowsAndMessaging::{
    GA_PARENT, GA_ROOT, GetAncestor, GetWindowThreadProcessId,
};

fn owned(pid: u32, window: isize, field: isize) -> bool {
    let (mut a, mut b) = (0, 0);
    // SAFETY: USER32 validates the launcher's opaque handles. PID outputs are local DWORDs.
    unsafe {
        let thread = GetWindowThreadProcessId(window as _, &mut a);
        pid != 0
            && thread != 0
            && a == pid
            && GetWindowThreadProcessId(field as _, &mut b) == thread
            && b == pid
            && GetAncestor(window as _, GA_ROOT) as isize == window
    }
}

fn matches_handle(
    api: &UIAutomation,
    element: &UIElement,
    pid: u32,
    hwnd: isize,
) -> uiautomation::Result<bool> {
    let reported = element.get_process_id()?;
    Ok(
        (reported == pid || (reported == 0 && element.get_framework_id()? == "WinForm"))
            && isize::from(element.get_native_window_handle()?) == hwnd
            && api.compare_elements(&api.element_from_handle(hwnd.into())?, element)?,
    )
}

fn main() -> Result<ExitCode, Box<dyn Error>> {
    std::panic::catch_unwind(probe).map_err(|_| "UI Automation probe interrupted")?
}

fn probe() -> Result<ExitCode, Box<dyn Error>> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    let [pid, nonce, window, control] = args.as_slice() else {
        return Err("expected fixture PID, nonce, window and textbox handles".into());
    };
    let pid = pid.parse::<u32>()?;
    let parent = window.parse::<isize>()?;
    let field = control.parse::<isize>()?;
    if !owned(pid, parent, field) {
        return Err("fixture process mismatch".into());
    }
    let api = UIAutomation::new()?;
    let window = api.element_from_handle(parent.into())?;
    let control = api.element_from_handle(field.into())?;
    let walker = api.get_control_view_walker()?;
    let valid = || -> uiautomation::Result<bool> {
        Ok(owned(pid, parent, field)
            && matches_handle(&api, &window, pid, parent)?
            && matches_handle(&api, &control, pid, field)?
            && window.get_control_type()? == ControlType::Window
            && control.get_control_type()? == ControlType::Edit
            && control.is_enabled()?
            && !control.is_password()?
            && window.get_name()? == format!("Talos-I360-{nonce}-target"))
    };
    let direct = || -> uiautomation::Result<bool> {
        // SAFETY: the caller has just verified both opaque HWNDs.
        let native_parent = unsafe { GetAncestor(field as _, GA_PARENT) } as isize;
        Ok(
            api.compare_elements(&walker.get_parent(&control)?, &window)?
                && api
                    .compare_elements(&api.get_raw_view_walker()?.get_parent(&control)?, &window)?
                && native_parent == parent,
        )
    };
    if !valid()? {
        return Err("fixture identity or target precondition failed".into());
    }
    if !direct()? {
        return Ok(ExitCode::from(77));
    }
    let value = control.get_pattern::<UIValuePattern>()?;
    if value.is_readonly()? || value.get_value()? != "initial" {
        return Err("fixture value precondition failed".into());
    }
    if !valid()? {
        return Err("fixture identity changed before dispatch".into());
    }
    if !direct()? {
        return Ok(ExitCode::from(77));
    }
    value.set_value("目标✓")?;
    Ok(ExitCode::SUCCESS)
}
