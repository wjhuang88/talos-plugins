//! Single-use pixels live only in the returned attachment. Retain the binding
//! without the image. Only a supervised, approved exchange may request one.
use super::{
    ExecutionControl, Failure, Instant, LIFETIME, ObservationRef, Provider, STALE, Session, Value,
    Window, check, fresh, json,
};
use std::{
    cell::Cell,
    rc::{Rc, Weak},
};

/// None at negotiation means semantic only. Even an empty set here
/// supports observe. Never obtain new grants by probing during dispatch.
#[derive(Clone, Copy, Default)]
pub(crate) struct Inputs {
    pub(crate) click: bool,
    pub(crate) scroll: bool,
    pub(crate) type_text: bool,
    pub(crate) press_key: bool,
}

impl Inputs {
    #[cfg(any(
        test,
        target_os = "windows",
        feature = "linux-visual",
        feature = "macos-visual"
    ))]
    pub(crate) const ALL: Self = Self {
        click: true,
        scroll: true,
        type_text: true,
        press_key: true,
    };

    pub(super) fn advertise(self, caps: &mut Vec<&'static str>) {
        caps.push("observe");
        for (enabled, name) in [
            (self.click, "click"),
            (self.scroll, "scroll"),
            (self.type_text, "type_text"),
            (self.press_key, "press_key"),
        ] {
            if enabled {
                caps.push(name);
            }
        }
    }

    pub(super) fn allows(self, gesture: super::Gesture<'_>) -> bool {
        use super::Gesture;
        match gesture {
            Gesture::Click(..) => self.click,
            Gesture::Scroll(..) => self.scroll,
            Gesture::Insert(_) => self.type_text,
            Gesture::Press(_) => self.press_key,
        }
    }
}

pub(crate) const MAX_PNG: usize = 2 * 1024 * 1024;

// Bind every direct provider child to exactly one native leaf. A virtual
// child, a duplicate, or an omitted leaf would invalidate the mask.
#[cfg(any(test, target_os = "windows"))]
pub(crate) fn match_children(native: &[isize], provider: &[isize]) -> Option<Vec<usize>> {
    if native.is_empty() || native.len() > super::MAX_CONTROLS || provider.len() != native.len() {
        return None;
    }
    let mut indexes = std::collections::HashMap::new();
    for (index, &handle) in provider.iter().enumerate() {
        if handle == 0 || indexes.insert(handle, index).is_some() {
            return None;
        }
    }
    native.iter().map(|handle| indexes.remove(handle)).collect()
}

#[derive(Clone, Copy, PartialEq, Eq)]
pub(crate) struct Extent {
    pub(crate) width: u32,
    pub(crate) height: u32,
    pub(crate) scale_milli: u32,
}

impl Extent {
    pub(crate) fn valid(self) -> bool {
        (1..=2048).contains(&self.width)
            && (1..=2048).contains(&self.height)
            && self.width * self.height <= 4_000_000
            && (1000..=5000).contains(&self.scale_milli)
    }
}

pub(crate) struct Capture {
    pub(crate) extent: Extent,
    pub(crate) png: Vec<u8>,
}

impl Capture {
    // The native adapter only accepts the in-memory output of its own
    // PNG encoder. Check the framing and dimensions again at the handoff.
    fn valid(&self) -> bool {
        let data = &self.png;
        self.extent.valid()
            && (45..=MAX_PNG).contains(&data.len())
            && data.starts_with(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR")
            && data[16..20] == self.extent.width.to_be_bytes()
            && data[20..24] == self.extent.height.to_be_bytes()
            && data[24..29] == [8, 2, 0, 0, 0]
            && data.ends_with(b"\0\0\0\0IEND\xaeB\x60\x82")
    }
}

/// A PNG for one approved local observation, outside the JSON receipt.
/// No Clone, Debug or serialization. The consumer owns disclosure and disposal.
pub struct Image {
    bytes: Vec<u8>,
    expires: Instant,
    owner: Weak<Cell<bool>>,
    pub(super) handoff: Instant,
}

impl Image {
    /// Move the PNG once before another exchange or session drop. Consume
    /// within the request deadline. The caller owns subsequent revocation.
    pub fn into_live_png(self) -> Option<(Vec<u8>, Instant)> {
        let received = self.owner.upgrade()?;
        if Instant::now() >= self.expires.min(self.handoff) {
            return None;
        }
        received.set(true);
        Some((self.bytes, self.expires))
    }
}

pub(super) struct Binding<D: Provider> {
    pub(super) reference: ObservationRef,
    pub(super) expires: Instant,
    pub(super) state: D::State,
    pub(super) layout: D::Layout,
    pub(super) extent: Extent,
    received: Rc<Cell<bool>>,
}

impl<D: Provider> Binding<D> {
    pub(super) fn received(&self) -> bool {
        self.received.get()
    }
}

impl<D: Provider> Session<D> {
    pub(super) fn capture(
        &mut self,
        window: Window,
        control: &ExecutionControl<'_>,
    ) -> Result<(Value, Image), Failure> {
        self.observation = None;
        self.visual = None;
        check(self.listed == Some(window) && self.id == Some(window.session))?;
        let (app, parent, end) = self.inventory.resolve(window).ok_or(STALE)?;
        let expires = end.min(Instant::now() + LIFETIME);
        // Bound native waits by the observation lifetime too. A reply
        // arriving after it must not start a read, even on a longer request.
        app.begin(control.deadline.min(expires));
        let state = app.state(parent).ok_or(STALE)?;
        let live = || !control.stopped() && Instant::now() < expires;
        let current = || live() && app.state(parent).as_ref() == Some(&state) && live();
        check(current())?;
        let layout = app.layout(&state, current).ok_or(STALE)?;
        check(current())?;
        let capture = app.capture(&state, &layout, current, control.cancelled);
        check(current() && app.current_layout(&state, &layout, current) && current())?;
        check(app.disclose(&layout) && live())?;
        let Capture { extent, png } = capture.filter(Capture::valid).ok_or(Failure::Unsupported)?;
        let reference = ObservationRef {
            window,
            observation: fresh()?,
        };
        let received = Rc::new(Cell::new(false));
        let owner = Rc::downgrade(&received);
        self.visual = Some(Binding {
            received,
            reference,
            expires,
            state,
            layout,
            extent,
        });
        let result = json!({"observed":{
            "observation":reference, "width":extent.width, "height":extent.height,
            "scale_milli":extent.scale_milli, "png_bytes":png.len(), "elements":[]
        }});
        Ok((
            result,
            Image {
                bytes: png,
                expires,
                owner,
                handoff: control.deadline,
            },
        ))
    }
}

#[cfg(test)]
pub(super) fn example() -> Capture {
    Capture {
        extent: Extent {
            width: 2,
            height: 1,
            scale_milli: 1500,
        },
        png: vec![
            137, 80, 78, 71, 13, 10, 26, 10, 0, 0, 0, 13, 73, 72, 68, 82, 0, 0, 0, 2, 0, 0, 0, 1,
            8, 2, 0, 0, 0, 123, 64, 232, 221, 0, 0, 0, 15, 73, 68, 65, 84, 120, 156, 99, 96, 248,
            207, 192, 192, 240, 31, 0, 6, 1, 1, 255, 93, 255, 77, 114, 0, 0, 0, 0, 73, 69, 78, 68,
            174, 66, 96, 130,
        ],
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn direct_provider_tree_must_cover_exactly_the_native_leaves() {
        assert_eq!(match_children(&[4, 7], &[7, 4]), Some(vec![1, 0]));
        for other in [&[4, 0][..], &[4, 7, 0], &[4, 4], &[4], &[4, 7, 9], &[4, 8]] {
            assert!(match_children(&[4, 7], other).is_none());
        }
        assert!(match_children(&[4, 4], &[4, 7]).is_none());
        assert!(match_children(&[4, 0], &[4, 0]).is_none());
        assert!(match_children(&[], &[]).is_none());
    }
    #[test]
    fn size_scale_format_and_expiry_are_checked_before_disclosure() {
        assert!(example().valid());
        for (width, height, scale_milli) in [
            (2049, 1, 1000),
            (2048, 2048, 1500),
            (0, 1, 1000),
            (2048, 0, 1000),
            (1, 1, 0),
            (u32::MAX, u32::MAX, 1000),
        ] {
            assert!(
                !Extent {
                    width,
                    height,
                    scale_milli
                }
                .valid()
            );
        }
        for scale_milli in [1000, 1500, 2000] {
            assert!(
                Extent {
                    width: 2000,
                    height: 2000,
                    scale_milli
                }
                .valid()
            );
        }
        for index in [0, 15, 18, 23, 24, 25, 28, example().png.len() - 1] {
            let mut image = example();
            image.png[index] ^= 1;
            assert!(!image.valid());
        }
        let mut image = example();
        image.png.resize(MAX_PNG + 1, 0);
        assert!(!image.valid());
        assert!(
            Image {
                bytes: example().png,
                owner: Weak::new(),
                handoff: Instant::now(),
                expires: Instant::now()
            }
            .into_live_png()
            .is_none()
        );
    }
}
