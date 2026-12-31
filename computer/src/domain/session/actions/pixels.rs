//! The same rectangles govern disclosure and targeted activation. Copy only
//! opaque interiors from a window-only source into a zeroed RGB image.
use super::{
    MAX_CONTROLS, Role,
    visual::{Capture, Extent, MAX_PNG},
};
use std::collections::HashSet;

#[derive(Clone, Copy, PartialEq, Eq)]
struct Rect {
    left: u32,
    top: u32,
    right: u32,
    bottom: u32,
}

impl Rect {
    fn overlaps(self, other: Self) -> bool {
        self.left < other.right
            && self.top < other.bottom
            && self.right > other.left
            && self.bottom > other.top
    }

    fn contains(self, x: u32, y: u32) -> bool {
        self.left <= x && x < self.right && self.top <= y && y < self.bottom
    }
}

#[cfg(any(test, target_os = "macos"))]
use super::Control;

pub(crate) enum Region<'a> {
    Control(&'a Role),
    #[cfg(any(test, target_os = "linux"))]
    Scrollbar,
}

#[derive(PartialEq, Eq)]
pub(crate) struct Mask {
    pub(crate) extent: Extent,
    visible: Vec<(usize, Rect)>,
}

impl Mask {
    /// Logical window units, integral scale, no scaling of the image.
    #[cfg(any(test, target_os = "macos"))]
    pub(crate) fn new<T>(
        size: (u32, u32),
        scale: u32,
        controls: &[Control<T>],
        bounds: impl Fn(&T) -> Option<[u32; 4]>,
    ) -> Option<Self> {
        Self::from_regions(
            size,
            scale,
            controls
                .iter()
                .map(|c| (Region::Control(&c.role), bounds(&c.handle))),
        )
    }

    pub(crate) fn from_regions<'a>(
        size: (u32, u32),
        scale: u32,
        controls: impl ExactSizeIterator<Item = (Region<'a>, Option<[u32; 4]>)>,
    ) -> Option<Self> {
        let extent = Extent {
            width: size.0.checked_mul(scale)?,
            height: size.1.checked_mul(scale)?,
            scale_milli: scale.checked_mul(1000)?,
        };
        if !(1..=2).contains(&scale)
            || !extent.valid()
            || !(1..=MAX_CONTROLS).contains(&controls.len())
            || encoded_len(extent) > MAX_PNG
        {
            return None;
        }
        let mut labels = HashSet::new();
        let mut visible = Vec::new();
        let mut reserved = Vec::new();
        for (index, (region, bounds)) in controls.enumerate() {
            // Even a completely masked editor must have unique identity
            // and disjoint geometry. It can never be selected by a pixel.
            let show = match region {
                Region::Control(role) => {
                    role.unique_label(&mut labels).then_some(())?;
                    matches!(role, Role::Button(_))
                }
                #[cfg(any(test, target_os = "linux"))]
                Region::Scrollbar => true,
            };
            let [x, y, w, h] = bounds?;
            let right = x.checked_add(w)?;
            let bottom = y.checked_add(h)?;
            if w <= 8 || h <= 8 || right > size.0 || bottom > size.1 {
                return None;
            }
            let rect = Rect {
                left: x,
                top: y,
                right,
                bottom,
            };
            if reserved.iter().any(|&other| rect.overlaps(other)) {
                return None;
            }
            reserved.push(rect);
            if show {
                visible.push((index, rect));
            }
        }
        if visible.is_empty() {
            return None;
        }
        for (_, rect) in &mut visible {
            rect.left = (rect.left + 4) * scale;
            rect.top = (rect.top + 4) * scale;
            rect.right = (rect.right - 4) * scale;
            rect.bottom = (rect.bottom - 4) * scale;
        }
        Some(Self { extent, visible })
    }

    pub(crate) fn target(&self, x: u32, y: u32) -> Option<usize> {
        self.visible
            .iter()
            .find_map(|(i, r)| r.contains(x, y).then_some(*i))
    }

    pub(crate) fn capture(&self, rgba: &[u8]) -> Option<Capture> {
        let extent = self.extent;
        let w = extent.width as usize;
        let h = extent.height as usize;
        if rgba.len() != w * h * 4 {
            return None;
        }
        let stride = w * 3 + 1;
        // A zero filter byte per row. Never copy the title, chrome or margins.
        let mut rgb = vec![0; stride * h];
        for (_, r) in &self.visible {
            let mut lo = [u8::MAX; 3];
            let mut hi = [0u8; 3];
            for y in r.top as usize..r.bottom as usize {
                for x in r.left as usize..r.right as usize {
                    let src = (y * w + x) * 4;
                    if rgba[src + 3] != 255 {
                        return None;
                    }
                    let dst = y * stride + x * 3 + 1;
                    let pixel = &rgba[src..src + 3];
                    for i in 0..3 {
                        lo[i] = lo[i].min(pixel[i]);
                        hi[i] = hi[i].max(pixel[i]);
                    }
                    rgb[dst..dst + 3].copy_from_slice(pixel);
                }
            }
            // A suppressed or blank capture cannot authorize a blind click.
            if !(0..3).any(|i| hi[i] - lo[i] >= 16) {
                return None;
            }
        }
        let png = encode(extent, &rgb);
        (png.len() == encoded_len(extent)).then_some(Capture { extent, png })
    }
}

// Bounded RGB PNG. Store complete DEFLATE blocks so the final size is
// known before native capture. No metadata, filesystem or image decoder.
const BLOCK: usize = u16::MAX as usize;

fn encoded_len(extent: Extent) -> usize {
    let n = (extent.width as usize * 3 + 1) * extent.height as usize;
    8 + 25 + 12 + 2 + n.div_ceil(BLOCK) * 5 + n + 4 + 12
}

fn chunk(out: &mut Vec<u8>, name: &[u8; 4], data: &[u8]) {
    out.extend((data.len() as u32).to_be_bytes());
    out.extend(name);
    out.extend(data);
    let mut crc = !0u32;
    for byte in name.iter().chain(data) {
        crc ^= u32::from(*byte);
        for _ in 0..8 {
            crc = (crc >> 1) ^ ((crc & 1).wrapping_neg() & 0xedb88320);
        }
    }
    out.extend((!crc).to_be_bytes());
}

fn encode(extent: Extent, rgb: &[u8]) -> Vec<u8> {
    let mut png = b"\x89PNG\r\n\x1a\n".to_vec();
    let mut header = extent.width.to_be_bytes().to_vec();
    header.extend(extent.height.to_be_bytes());
    header.extend([8, 2, 0, 0, 0]);
    chunk(&mut png, b"IHDR", &header);
    let mut stream = vec![0x78, 0x01];
    let (mut a, mut b) = (1u32, 0u32);
    let mut blocks = rgb.chunks(BLOCK);
    while let Some(part) = blocks.next() {
        stream.push(u8::from(blocks.len() == 0));
        let len = part.len() as u16;
        stream.extend(len.to_le_bytes());
        stream.extend((!len).to_le_bytes());
        stream.extend(part);
        for &value in part {
            a = (a + u32::from(value)) % 65521;
            b = (b + a) % 65521;
        }
    }
    stream.extend(((b << 16) | a).to_be_bytes());
    chunk(&mut png, b"IDAT", &stream);
    chunk(&mut png, b"IEND", &[]);
    png
}

#[cfg(test)]
mod tests {
    use super::*;

    fn button(name: &str, handle: [u32; 4]) -> Control<[u32; 4]> {
        Control {
            role: Role::Button(name.into()),
            handle,
        }
    }

    #[test]
    fn hit_and_mask_share_inset_half_open_pixel_bounds() {
        let row = [button("A", [0, 0, 10, 10]), button("B", [10, 0, 10, 10])];
        let surface = Mask::new((20, 10), 2, &row, |r| Some(*r)).unwrap();
        let mut pixels = [255; 40 * 20 * 4];
        assert!(surface.capture(&pixels).is_none());
        for x in [8, 28] {
            pixels[(8 * 40 + x) * 4] = 64;
        }
        let png = surface.capture(&pixels).unwrap().png;
        for y in 0..20 {
            for x in 0..40 {
                let hit = match (x, y) {
                    (8..12, 8..12) => Some(0),
                    (28..32, 8..12) => Some(1),
                    _ => None,
                };
                assert_eq!(surface.target(x, y), hit);
                let i = (48 + y * 121 + 1 + x * 3) as usize;
                assert_eq!(
                    &png[i..i + 3],
                    if hit.is_some() {
                        let offset = ((y * 40 + x) * 4) as usize;
                        &pixels[offset..offset + 3]
                    } else {
                        &[0, 0, 0][..]
                    }
                );
            }
        }
        assert!(surface.capture(&pixels[1..]).is_none());
        pixels[4 * (8 * 40 + 8) + 3] = 254;
        assert!(surface.capture(&pixels).is_none());
        for px in pixels.as_chunks_mut::<4>().0 {
            px.copy_from_slice(&[0, 0, 0, 255]);
        }
        assert!(surface.capture(&pixels).is_none());
    }

    #[test]
    fn editor_is_black_unselectable_and_still_reserves_its_bounds() {
        let edit = (Region::Control(&Role::Edit), Some([0, 0, 10, 10]));
        let bar = (Region::Scrollbar, Some([10, 0, 10, 10]));
        let m = Mask::from_regions((20, 10), 1, [edit, bar].into_iter()).unwrap();
        assert_eq!(m.target(4, 4), None);
        assert_eq!(m.target(14, 4), Some(1));
        let mut rgba = [255; 20 * 10 * 4];
        rgba[(20 * 4 + 14) * 4] = 32;
        let png = m.capture(&rgba).unwrap().png;
        for y in 0..10 {
            let i = 48 + y * 61 + 1;
            assert_eq!(&png[i..i + 30], &[0; 30]);
        }
        for other in [
            (Region::Control(&Role::Edit), Some([10, 0, 10, 10])),
            (Region::Scrollbar, Some([9, 0, 10, 10])),
        ] {
            assert!(
                Mask::from_regions(
                    (20, 10),
                    1,
                    [(Region::Control(&Role::Edit), Some([0, 0, 10, 10])), other].into_iter()
                )
                .is_none()
            );
        }
    }

    #[test]
    fn refuse_uncertain_surfaces_and_oversized_output_before_capture() {
        let good = [0, 0, 10, 10];
        for bad in [
            [9, 0, 10, 10],
            [0, 9, 10, 10],
            [12, 0, 9, 10],
            [11, 0, 8, 10],
            [u32::MAX, 0, 10, 10],
        ] {
            let buttons = [button("A", good), button("B", bad)];
            assert!(Mask::new((20, 20), 1, &buttons, |r| Some(*r)).is_none());
        }
        for role in [Role::Button("a".into()), Role::Button("bad\n".into())] {
            let buttons = [
                button("A", good),
                Control {
                    role,
                    handle: [10, 0, 10, 10],
                },
            ];
            assert!(Mask::new((20, 20), 1, &buttons, |r| Some(*r)).is_none());
        }
        for (size, scale) in [
            ((500, 400), 2),
            ((10, 10), 3),
            ((u32::MAX, 5), 2),
            ((2049, 10), 1),
        ] {
            assert!(Mask::new(size, scale, &[button("A", good)], |r| Some(*r)).is_none());
        }
    }
}
