//! Opt-in metadata only. Start a new private AppKit child, never take a
//! target PID. No pixels, actions, window names or native error reporting.
use super::*;
use crate::domain::session::native::Desktop;
use std::{
    io::{BufRead, BufReader, Write},
    process::{Child as AppKitChild, Command, Stdio},
};

type Result<T> = std::result::Result<T, &'static str>;

// Only the isolated test process writes these fixed markers. Flush before
// each operation so a native termination can still be localized without
// exporting stderr, a stack trace, native metadata or any fixture data.
fn entering(name: &'static str) {
    let mut output = std::io::stdout().lock();
    let _ = writeln!(output, "\nTALOS_APPKIT_ENTER={name}");
    let _ = output.flush();
}

// The instrumented Objective-C object is compiled separately for this
// test. The C side can pass an integer only. No native strings or data.
#[unsafe(no_mangle)]
extern "C" fn talos_metadata_stage(stage: i32) {
    let step = match stage {
        1 => "pool",
        2 => "preflight",
        3 => "displays",
        4 => "display-bounds",
        5 => "mirror",
        6 => "mode-copy",
        7 => "mode-size",
        8 => "mode-pixels",
        9 => "mode-release",
        10 => "window-list",
        11 => "window-rows",
        12 => "window-release",
        13 => "access-again",
        14 => "pool-end",
        15 => "shareable",
        16 => "shareable-rows",
        17 => "window-filter",
        18 => "filter-geometry",
        19 => "display-init",
        20 => "cursor-level",
        21 => "above-maximum",
        22 => "overlay-level",
        23 => "saver-level",
        24 => "above-saver",
        25 => "dock-level",
        26 => "menu-level",
        27 => "status-level",
        28 => "above-menu",
        29 => "below-normal",
        30 => "other-level",
        31 => "unit-alpha",
        32 => "fractional-alpha",
        33 => "unknown-alpha",
        34 => "display-sized",
        35 => "other-size",
        36 => "filtered-clear",
        37 => "filtered-contained",
        38 => "filtered-other",
        39 => "maximum-level",
        40 => "assistive-level",
        _ => "unknown",
    };
    entering(step);
}

// Matches the private C selector. Only the test binary interprets failures.
fn selection(surface: &mut Surface) -> Result<()> {
    // SAFETY: the same checked AX geometry and synchronous call as Surface::checked.
    Err(match unsafe { talos_surface(surface) } {
        0 => return Ok(()),
        1 => "access",
        2 => "display",
        3 => "mode",
        4 => "metadata",
        5 => "ambiguous",
        6 => "geometry",
        7 => "identity",
        8 => "opacity",
        9 => "sharing",
        10 => "covered",
        11 => "missing",
        12 => "own-layer",
        13 => "zero-alpha",
        14 => "containing-layer",
        15 => "partial-layer",
        16 => "containing-peer",
        _ => "unknown",
    })
}

fn inspect(pid: u32) -> Result<()> {
    entering("bind");
    let mut app = Application::bind(pid).ok_or("bind")?;
    let limit = Instant::now() + Duration::from_secs(10);
    let live = || Instant::now() < limit;
    entering("inventory");
    let windows = app.windows(live).ok_or("inventory")?;
    let [parent] = windows.as_slice() else {
        return Err("window");
    };
    entering("state");
    let state = app.state(parent).ok_or("state")?;
    let current = || live() && app.state(parent).as_ref() == Some(&state) && live();
    if !current() {
        return Err("active");
    }
    if profile().is_none() {
        return Err("access");
    }
    let mut surface = Surface::from_ax(app.process.pid, state.bounds).ok_or("points")?;
    let mut buttons = 0;
    entering("children");
    for child in parent
        .elements(kAXChildrenAttribute, MAX_CONTROLS)
        .ok_or("children")?
    {
        if !current() || child.pid() != Some(app.process.pid) {
            return Err("owner");
        }
        entering("leaf");
        match leaf(&child) {
            Some(true) => {}
            Some(false) => return Err("nonleaf"),
            None => return Err("child-error"),
        }
        entering("role");
        if child.matches(kAXRoleAttribute, kAXStaticTextRole) == Some(true) {
            if parent.related(kAXTitleUIElementAttribute).as_ref() != Some(&child) {
                return Err("title");
            }
            surface
                .relative(child.bounds().ok_or("title-bounds")?)
                .ok_or("title-points")?;
            continue;
        }
        if child.matches(kAXRoleAttribute, kAXButtonRole) != Some(true) {
            return Err("role");
        }
        if plain(child.attribute(kAXSubroleAttribute)) != Some(true) {
            return Err("decoration");
        }
        entering("action");
        if child.flag(kAXEnabledAttribute) != Some(true) || child.supports_press() != Some(true) {
            return Err("action");
        }
        entering("parent");
        if child.related(kAXWindowAttribute).as_ref() != Some(parent)
            || child.related(kAXParentAttribute).as_ref() != Some(parent)
        {
            return Err("parent");
        }
        entering("bounds");
        let (x, y) = child
            .bounds()
            .and_then(|b| b.center_in(state.bounds))
            .ok_or("containment")?;
        entering("hit");
        if app.root.as_ref().and_then(|a| a.hit(x, y)).as_ref() != Some(&child) {
            return Err("hit");
        }
        entering("inspection");
        let item = app
            .inspect(parent, &child, &state, current)
            .ok_or("inspection")?
            .ok_or("eligibility")?;
        surface
            .relative(item.handle.bounds)
            .ok_or("button-points")?;
        buttons += 1;
    }
    if buttons != 2 || !current() {
        return Err("count");
    }
    entering("selection");
    selection(&mut surface)?;
    entering("layout");
    let layout = app.layout(&state, current).ok_or("layout")?;
    entering("recheck");
    if !current() || layout.surface != surface || !app.current_layout(&state, &layout, current) {
        return Err("unstable");
    }
    entering("filter");
    // SAFETY: borrow no addresses. Drop the one retained filter without
    // configuring a stream or asking ScreenCaptureKit for an image.
    let _filter = Filter(NonNull::new(unsafe { talos_prepare(surface) }).ok_or("filter")?);
    entering("changed");
    if !current() || !app.current_layout(&state, &layout, current) {
        return Err("changed");
    }
    entering("release");
    Ok(())
}

// Reap our own child on an early return or failed assertion too. The
// external launcher also bounds the entire process group, including READY.
struct Fixture(AppKitChild);

impl Drop for Fixture {
    fn drop(&mut self) {
        if !matches!(self.0.try_wait(), Ok(Some(_))) {
            let _ = self.0.kill();
            let _ = self.0.wait();
        }
    }
}

#[test]
#[ignore = "only the isolated, explicitly approved AppKit button fixture"]
fn isolated_appkit_metadata() {
    assert!(std::env::var("TALOS_LOCAL_BUTTON_PROBE").as_deref() == Ok("approved"));
    let binary = std::env::current_dir().unwrap().join("actions-app");
    assert!(binary.is_absolute() && binary.is_file() && !binary.is_symlink());
    entering("launch");
    let mut fixture = Fixture(
        Command::new(binary)
            .arg("--isolated")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .stderr(Stdio::null())
            .spawn()
            .unwrap(),
    );
    let child = &mut fixture.0;
    // The disposable app terminates when its private pipe is closed.
    let mut lines = BufReader::new(child.stdout.take().unwrap()).lines();
    let ready = lines.next().unwrap().unwrap();
    assert!(ready.starts_with(&format!("READY {} 400 ", child.id())));
    assert!(child.try_wait().unwrap().is_none());
    let result = inspect(child.id());
    entering("finish");
    child
        .stdin
        .as_mut()
        .unwrap()
        .write_all(b"finish\n")
        .unwrap();
    entering("readback");
    assert!(lines.next().unwrap().unwrap() == "READBACK 0 0 0");
    assert!(child.wait().unwrap().success() && lines.next().is_none());
    println!("\nTALOS_APPKIT_STAGE={}", result.err().unwrap_or("ready"));
    std::io::stdout().flush().unwrap();
    assert!(result.is_ok());
}
