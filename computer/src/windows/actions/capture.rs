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
    Foundation::Metadata::{ApiInformation, IApiInformationStatics},
    Graphics::{
        Capture::{
            Direct3D11CaptureFrame, Direct3D11CaptureFramePool, GraphicsCaptureItem,
            GraphicsCaptureSession, IDirect3D11CaptureFramePoolStatics2,
            IGraphicsCaptureSessionStatics,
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
                RO_INIT_MULTITHREADED, RoGetActivationFactory, RoInitialize, RoUninitialize,
            },
        },
    },
    core::{Interface, RuntimeName, Type, h},
};

// The static WinRT methods in windows 0.62 cache agile factories across
// RoUninitialize. A capabilities probe may own the last apartment in the
// process. Acquire scoped factories for each call, including later sessions
// in an embedding process. None can outlive the worker's runtime guard.
struct Runtime(std::marker::PhantomData<std::rc::Rc<()>>);

impl Runtime {
    fn enter() -> Option<Self> {
        // SAFETY: balances S_OK and S_FALSE on the same MTA thread.
        unsafe { RoInitialize(RO_INIT_MULTITHREADED) }.ok()?;
        Some(Self(std::marker::PhantomData))
    }

    fn supported(&self) -> Option<bool> {
        // SAFETY: use each generated interface with its own vtable and
        // initialized output. As in the windows 0.62 projection, pass the
        // transparent HSTRING handles by value, not pointers to UTF-16 text.
        // Both handles refer to static literals and remain borrowed.
        unsafe {
            let session: IGraphicsCaptureSessionStatics =
                RoGetActivationFactory(&GraphicsCaptureSession::NAME.into()).ok()?;
            let mut available = false;
            (session.vtable().IsSupported)(session.as_raw(), &mut available)
                .ok()
                .ok()?;
            if !available {
                return Some(false);
            }
            let info: IApiInformationStatics =
                RoGetActivationFactory(&ApiInformation::NAME.into()).ok()?;
            let class = h!("Windows.Graphics.Capture.GraphicsCaptureSession");
            let property = h!("IncludeSecondaryWindows");
            let mut present = false;
            (info.vtable().IsPropertyPresent)(
                info.as_raw(),
                std::mem::transmute_copy(class),
                std::mem::transmute_copy(property),
                &mut present,
            )
            .ok()
            .ok()?;
            Some(present)
        }
    }

    fn interop(&self) -> Option<IGraphicsCaptureItemInterop> {
        // SAFETY: request the interop interface of the system capture item.
        unsafe { RoGetActivationFactory(&GraphicsCaptureItem::NAME.into()) }.ok()
    }

    fn pool(&self, device: &IDirect3DDevice, size: SizeInt32) -> Option<Pool> {
        // SAFETY: use the generated free-threaded ABI with a live WinRT
        // device. Adopt the returned reference once and only on success.
        unsafe {
            let factory: IDirect3D11CaptureFramePoolStatics2 =
                RoGetActivationFactory(&Direct3D11CaptureFramePool::NAME.into()).ok()?;
            let mut raw = null_mut();
            (factory.vtable().CreateFreeThreaded)(
                factory.as_raw(),
                device.as_raw(),
                DirectXPixelFormat::B8G8R8A8UIntNormalized,
                1,
                size,
                &mut raw,
            )
            .ok()
            .ok()?;
            Some(Pool(Type::from_abi(raw).ok()?))
        }
    }
}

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

#[derive(Clone, Copy, PartialEq, Eq)]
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
    // Passive query only. No target, enumeration or permission request.
    Runtime::enter()
        .and_then(|runtime| runtime.supported())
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
    let runtime = Runtime::enter()?;
    if !runtime.supported()? {
        return None;
    }
    let hwnd = HWND(state.window as _);
    let interop = runtime.interop()?;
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
    // A monitor, DWM frame or cloak transition can change the crop even
    // without a size change. Never use an old offset on a new frame.
    let bound = || {
        current()
            && item.Size().ok() == Some(size)
            && region(hwnd, state, size) == Some(area)
            && current()
    };
    let extent = Extent {
        width: area.width as u32,
        height: area.height as u32,
        scale_milli,
    };
    let graphics = Graphics::new()?;
    let pool = runtime.pool(&graphics.device, size)?;
    let session = Session(pool.0.CreateCaptureSession(&item).ok()?);
    session.0.SetIsCursorCaptureEnabled(false).ok()?;
    session.0.SetIncludeSecondaryWindows(false).ok()?;
    if session.0.IsCursorCaptureEnabled().ok()?
        || session.0.IncludeSecondaryWindows().ok()?
        || !bound()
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
    if frame.0.ContentSize().ok()? != size || !bound() {
        return None;
    }
    let mut pixels = graphics.pixels(&frame, size, area)?;
    drop(frame);
    drop(session);
    drop(pool);
    if !bound() {
        return None;
    }
    layout.redact(state, &mut pixels)?;
    let png = encode(extent, &pixels)?;
    bound().then_some(Capture { extent, png })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn passive_probe_then_graphics_and_png_without_a_target() {
        for _ in 0..3 {
            exercise();
        }
    }

    fn exercise() {
        // Match the helper's order on a single worker. Do not resolve any
        // HWND, create a capture item, start capture or access a surface.
        let available = supported();
        let _apartment = crate::windows::Apartment::enter().expect("MTA");
        let runtime = Runtime::enter().expect("Windows Runtime");
        assert_eq!(runtime.supported().unwrap_or(false), available);
        if available {
            let _interop = runtime.interop().expect("capture interop");
            let graphics = Graphics::new().expect("D3D11");
            let _pool = runtime
                .pool(
                    &graphics.device,
                    SizeInt32 {
                        Width: 400,
                        Height: 260,
                    },
                )
                .expect("empty pool");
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
