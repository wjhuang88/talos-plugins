//! One WGC item for one HWND, no monitor fallback. Only the captured window's client
//! pixels are exported. Suppress cursor and secondary windows before starting.
use super::{Dpi, State, surface::Layout};
use crate::domain::session::actions::visual::{Capture, Extent, MAX_PNG};
use std::{
    mem::size_of,
    ptr::null_mut,
    time::{Duration, Instant},
};
use windows::{
    Graphics::{
        Capture::{
            Direct3D11CaptureFrame, Direct3D11CaptureFramePool, GraphicsCaptureItem,
            GraphicsCaptureSession,
        },
        DirectX::{Direct3D11::IDirect3DDevice, DirectXPixelFormat},
        SizeInt32,
    },
    Win32::{
        Foundation::{HGLOBAL, HMODULE, HWND, RECT},
        Graphics::{
            Direct3D::{D3D_DRIVER_TYPE_HARDWARE, D3D_DRIVER_TYPE_WARP},
            Direct3D11::*,
            Dwm::{DWMWA_CLOAKED, DWMWA_EXTENDED_FRAME_BOUNDS, DwmGetWindowAttribute},
            Dxgi::{Common::DXGI_FORMAT_B8G8R8A8_UNORM, IDXGIDevice},
            Imaging::{
                CLSID_WICPngEncoder, GUID_WICPixelFormat24bppBGR, IWICBitmapEncoder,
                WICBitmapEncoderNoCache,
            },
        },
        System::{
            Com::{
                CLSCTX_INPROC_SERVER, CoCreateInstance, STATFLAG_NONAME, STATSTG, STREAM_SEEK_SET,
                StructuredStorage::CreateStreamOnHGlobal,
            },
            WinRT::{
                Direct3D11::{CreateDirect3D11DeviceFromDXGIDevice, IDirect3DDxgiInterfaceAccess},
                Graphics::Capture::IGraphicsCaptureItemInterop,
                RO_INIT_MULTITHREADED, RoInitialize, RoUninitialize,
            },
        },
    },
    core::{Interface, factory},
};

struct Runtime;
impl Drop for Runtime {
    fn drop(&mut self) {
        // SAFETY: exactly one successful RoInitialize on this worker.
        unsafe { RoUninitialize() }
    }
}

struct Pool(Direct3D11CaptureFramePool);
impl Drop for Pool {
    fn drop(&mut self) {
        let _ = self.0.Close();
    }
}

struct Session(GraphicsCaptureSession);
impl Drop for Session {
    fn drop(&mut self) {
        let _ = self.0.Close();
    }
}

struct Frame(Direct3D11CaptureFrame);
impl Drop for Frame {
    fn drop(&mut self) {
        let _ = self.0.Close();
    }
}

struct Graphics {
    engine: ID3D11Device,
    context: ID3D11DeviceContext,
    device: IDirect3DDevice,
}

impl Graphics {
    fn new() -> Option<Self> {
        // Hardware and WARP expose the same window-scoped WGC source.
        for driver in [D3D_DRIVER_TYPE_HARDWARE, D3D_DRIVER_TYPE_WARP] {
            let (mut engine, mut context) = (None, None);
            // SAFETY: no explicit adapter or software module. Both out slots are
            // independent and the resulting interfaces are owned on this thread.
            let result = unsafe {
                D3D11CreateDevice(
                    None,
                    driver,
                    HMODULE::default(),
                    D3D11_CREATE_DEVICE_BGRA_SUPPORT,
                    None,
                    D3D11_SDK_VERSION,
                    Some(&mut engine),
                    None,
                    Some(&mut context),
                )
            };
            if result.is_err() {
                continue;
            }
            let engine = engine?;
            let dxgi: IDXGIDevice = engine.cast().ok()?;
            // SAFETY: dxgi is the device just created for this capture.
            let device = unsafe { CreateDirect3D11DeviceFromDXGIDevice(&dxgi) }
                .ok()?
                .cast()
                .ok()?;
            return Some(Self {
                engine,
                context: context?,
                device,
            });
        }
        None
    }

    fn pixels(&self, frame: &Frame, size: SizeInt32, region: Region) -> Option<Vec<u8>> {
        let access: IDirect3DDxgiInterfaceAccess = frame.0.Surface().ok()?.cast().ok()?;
        // SAFETY: the retained frame owns this surface until the copy completes.
        let source: ID3D11Texture2D = unsafe { access.GetInterface() }.ok()?;
        let mut desc = D3D11_TEXTURE2D_DESC::default();
        // SAFETY: writable descriptor, live texture.
        unsafe { source.GetDesc(&mut desc) };
        if desc.Width != size.Width as u32
            || desc.Height != size.Height as u32
            || desc.Format != DXGI_FORMAT_B8G8R8A8_UNORM
            || desc.ArraySize != 1
            || desc.MipLevels != 1
            || desc.SampleDesc.Count != 1
        {
            return None;
        }
        desc.Usage = D3D11_USAGE_STAGING;
        desc.BindFlags = 0;
        desc.CPUAccessFlags = D3D11_CPU_ACCESS_READ.0 as u32;
        desc.MiscFlags = 0;
        let mut staging = None;
        // SAFETY: same device, matching dimensions, format and sample count.
        unsafe { self.engine.CreateTexture2D(&desc, None, Some(&mut staging)) }.ok()?;
        let staging = staging?;
        let mut mapped = D3D11_MAPPED_SUBRESOURCE::default();
        // SAFETY: staging is distinct. Map synchronizes the GPU copy before readback.
        unsafe {
            self.context.CopyResource(&staging, &source);
            self.context
                .Map(&staging, 0, D3D11_MAP_READ, 0, Some(&mut mapped))
                .ok()?;
        }
        let mut bgr = Vec::with_capacity(region.width * region.height * 3);
        let pitch = mapped.RowPitch as usize;
        let valid = !mapped.pData.is_null()
            && pitch >= desc.Width as usize * 4
            && pitch
                .checked_mul(desc.Height as usize)
                .is_some_and(|n| n <= isize::MAX as usize);
        if valid {
            for y in region.top..region.top + region.height {
                // SAFETY: region is checked against the matching WGC texture.
                // Borrow only initialized source pixels, never stride padding.
                let row = unsafe {
                    let first = mapped.pData.cast::<u8>().add(y * pitch + region.left * 4);
                    std::slice::from_raw_parts(first, region.width * 4)
                };
                for pixel in row.as_chunks::<4>().0 {
                    if pixel[3] != 255 {
                        // Never disclose color channels from masked or translucent pixels.
                        bgr.clear();
                        break;
                    }
                    bgr.extend_from_slice(&pixel[..3]);
                }
                if bgr.is_empty() {
                    break;
                }
            }
        }
        // SAFETY: one successful mapping, no borrowed rows survive this point.
        unsafe { self.context.Unmap(&staging, 0) };
        (bgr.len() == region.width * region.height * 3).then_some(bgr)
    }
}

#[derive(Clone, Copy)]
struct Region {
    left: usize,
    top: usize,
    width: usize,
    height: usize,
}

fn region(hwnd: HWND, state: State, size: SizeInt32) -> Option<Region> {
    let mut bounds = RECT::default();
    let mut cloaked = 1u32;
    // SAFETY: the attribute determines the exact output layout and size.
    unsafe {
        DwmGetWindowAttribute(
            hwnd,
            DWMWA_CLOAKED,
            (&raw mut cloaked).cast(),
            size_of::<u32>() as u32,
        )
        .ok()?;
        DwmGetWindowAttribute(
            hwnd,
            DWMWA_EXTENDED_FRAME_BOUNDS,
            (&raw mut bounds).cast(),
            size_of::<RECT>() as u32,
        )
        .ok()?;
    }
    if cloaked != 0
        || bounds.right.checked_sub(bounds.left)? != size.Width
        || bounds.bottom.checked_sub(bounds.top)? != size.Height
    {
        return None;
    }
    let [x, y, width, height] = state.client;
    let left = x.checked_sub(bounds.left)?;
    let top = y.checked_sub(bounds.top)?;
    if left < 0
        || top < 0
        || width <= 0
        || height <= 0
        || left.checked_add(width)? > size.Width
        || top.checked_add(height)? > size.Height
    {
        return None;
    }
    Some(Region {
        left: left as usize,
        top: top as usize,
        width: width as usize,
        height: height as usize,
    })
}

fn encode(extent: Extent, pixels: &[u8]) -> Option<Vec<u8>> {
    if !extent.valid() || pixels.len() != (extent.width * extent.height * 3) as usize {
        return None;
    }
    // SAFETY: use the Windows PNG encoder class directly, with an owned in-memory
    // stream. No path, metadata, color context or arbitrary codec selection.
    unsafe {
        let stream = CreateStreamOnHGlobal(HGLOBAL(null_mut()), true).ok()?;
        let encoder: IWICBitmapEncoder =
            CoCreateInstance(&CLSID_WICPngEncoder, None, CLSCTX_INPROC_SERVER).ok()?;
        encoder.Initialize(&stream, WICBitmapEncoderNoCache).ok()?;
        let (mut frame, mut options) = (None, None);
        encoder.CreateNewFrame(&mut frame, &mut options).ok()?;
        let frame = frame?;
        frame.Initialize(options.as_ref()).ok()?;
        frame.SetSize(extent.width, extent.height).ok()?;
        let mut format = GUID_WICPixelFormat24bppBGR;
        frame.SetPixelFormat(&mut format).ok()?;
        if format != GUID_WICPixelFormat24bppBGR {
            return None;
        }
        frame
            .WritePixels(extent.height, extent.width * 3, pixels)
            .ok()?;
        frame.Commit().ok()?;
        encoder.Commit().ok()?;
        let mut stat = STATSTG::default();
        stream.Stat(&mut stat, STATFLAG_NONAME).ok()?;
        let size = usize::try_from(stat.cbSize).ok()?;
        if !(33..=MAX_PNG).contains(&size) {
            return None;
        }
        stream.Seek(0, STREAM_SEEK_SET, None).ok()?;
        let mut bytes = vec![0u8; size];
        let mut read = 0;
        stream
            .Read(bytes.as_mut_ptr().cast(), size as u32, Some(&mut read))
            .ok()
            .ok()?;
        (read as usize == size).then_some(bytes)
    }
}

pub(super) fn supported() -> bool {
    use windows::Foundation::Metadata::ApiInformation;
    use windows::core::h;
    // SAFETY: query platform support only. This creates no capture target,
    // enumerates no windows and never requests permission.
    if unsafe { RoInitialize(RO_INIT_MULTITHREADED) }.is_err() {
        return false;
    }
    let _runtime = Runtime;
    GraphicsCaptureSession::IsSupported().unwrap_or(false)
        && ApiInformation::IsPropertyPresent(
            h!("Windows.Graphics.Capture.GraphicsCaptureSession"),
            h!("IncludeSecondaryWindows"),
        )
        .unwrap_or(false)
}

pub(super) fn one(state: State, layout: &Layout, current: impl Fn() -> bool) -> Option<Capture> {
    let _dpi = Dpi::enter()?;
    use windows_sys::Win32::UI::HiDpi::{
        DPI_AWARENESS_PER_MONITOR_AWARE, GetAwarenessFromDpiAwarenessContext,
        GetWindowDpiAwarenessContext,
    };
    // SAFETY: these queries borrow an HWND. Refuse virtualized client coordinates.
    let awareness = unsafe {
        GetAwarenessFromDpiAwarenessContext(GetWindowDpiAwarenessContext(state.window as _))
    };
    if awareness != DPI_AWARENESS_PER_MONITOR_AWARE {
        return None;
    }
    if !current() {
        return None;
    }
    // SAFETY: this worker already owns an MTA. Balance even S_FALSE.
    unsafe { RoInitialize(RO_INIT_MULTITHREADED) }.ok()?;
    let _runtime = Runtime;
    if !GraphicsCaptureSession::IsSupported().ok()? {
        return None;
    }
    let hwnd = HWND(state.window as _);
    let interop = factory::<GraphicsCaptureItem, IGraphicsCaptureItemInterop>().ok()?;
    if !current() {
        return None;
    }
    // SAFETY: retained UIA top-level identity, process and foreground were
    // checked directly above. The item binds only to this window.
    let item: GraphicsCaptureItem = unsafe { interop.CreateForWindow(hwnd) }.ok()?;
    let size = item.Size().ok()?;
    let scale_milli = state.dpi.checked_mul(1000)?.checked_add(48)? / 96;
    let full = Extent {
        width: size.Width.try_into().ok()?,
        height: size.Height.try_into().ok()?,
        scale_milli,
    };
    if !full.valid() {
        return None;
    }
    let area = region(hwnd, state, size)?;
    let extent = Extent {
        width: area.width as u32,
        height: area.height as u32,
        scale_milli,
    };
    let graphics = Graphics::new()?;
    let pool = Pool(
        Direct3D11CaptureFramePool::CreateFreeThreaded(
            &graphics.device,
            DirectXPixelFormat::B8G8R8A8UIntNormalized,
            1,
            size,
        )
        .ok()?,
    );
    let session = Session(pool.0.CreateCaptureSession(&item).ok()?);
    session.0.SetIsCursorCaptureEnabled(false).ok()?;
    session.0.SetIncludeSecondaryWindows(false).ok()?;
    if session.0.IsCursorCaptureEnabled().ok()?
        || session.0.IncludeSecondaryWindows().ok()?
        || !current()
    {
        return None;
    }
    session.0.StartCapture().ok()?;
    let deadline = Instant::now() + Duration::from_secs(3);
    let frame = loop {
        if !current() || Instant::now() >= deadline {
            return None;
        }
        match pool.0.TryGetNextFrame() {
            Ok(frame) => break Frame(frame),
            // The WinRT projection maps a null frame (no image yet) to Error::empty.
            Err(error) if error.code() == windows::core::Error::empty().code() => {
                std::thread::sleep(Duration::from_millis(8));
            }
            Err(_) => return None,
        }
    };
    if frame.0.ContentSize().ok()? != size || item.Size().ok()? != size || !current() {
        return None;
    }
    let mut pixels = graphics.pixels(&frame, size, area)?;
    drop(frame);
    drop(session);
    drop(pool);
    if !current() {
        return None;
    }
    layout.redact(state, &mut pixels)?;
    let png = encode(extent, &pixels)?;
    current().then_some(Capture { extent, png })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn passive_probe_then_graphics_and_png_without_a_target() {
        // Match the helper's order on a single worker. Do not resolve any
        // HWND, create a capture item, start capture or access a surface.
        let available = supported();
        let _apartment = crate::windows::Apartment::enter().expect("MTA");
        // SAFETY: same MTA thread, balanced by the guard below.
        unsafe { RoInitialize(RO_INIT_MULTITHREADED) }.expect("Windows Runtime");
        let _runtime = Runtime;
        if available {
            assert!(GraphicsCaptureSession::IsSupported().expect("second support query"));
            let _ = factory::<GraphicsCaptureItem, IGraphicsCaptureItemInterop>()
                .expect("capture interop");
            let graphics = Graphics::new().expect("D3D11");
            let _pool = Pool(
                Direct3D11CaptureFramePool::CreateFreeThreaded(
                    &graphics.device,
                    DirectXPixelFormat::B8G8R8A8UIntNormalized,
                    1,
                    SizeInt32 {
                        Width: 400,
                        Height: 260,
                    },
                )
                .expect("empty pool"),
            );
        }
        let extent = Extent {
            width: 400,
            height: 260,
            scale_milli: 1000,
        };
        let bgr = [255, 0, 0].repeat(400 * 260);
        assert!(encode(extent, &bgr[1..]).is_none());
        let png = encode(extent, &bgr).expect("in-memory WIC PNG");
        assert!(png.starts_with(b"\x89PNG\r\n\x1a\n\0\0\0\rIHDR"));
        assert_eq!(png[16..20], 400u32.to_be_bytes());
        assert_eq!(png[20..24], 260u32.to_be_bytes());
        assert_eq!(png[24..29], [8, 2, 0, 0, 0]);
        assert!(png.ends_with(b"\0\0\0\0IEND\xaeB\x60\x82"));
    }
}
