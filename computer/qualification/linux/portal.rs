//! Operator-invoked availability check. Never start a portal, request access,
//! enumerate a source or treat a property as an active session.
#[cfg(not(target_os = "linux"))]
fn main() {
    std::process::exit(77);
}

#[cfg(target_os = "linux")]
fn main() {
    use std::{env, time::Duration};

    let address = env::var("DBUS_SESSION_BUS_ADDRESS").unwrap_or_default();
    if !env::args_os().skip(1).eq(["--isolated-wayland"])
        || env::var("XDG_SESSION_TYPE").as_deref() != Ok("wayland")
        || !env::var("WAYLAND_DISPLAY").is_ok_and(|display| !display.is_empty())
        || !portal::local_address(&address)
    {
        eprintln!("requires --isolated-wayland on a disposable Wayland session with a local bus");
        std::process::exit(2);
    }

    let report = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .ok()
        .and_then(|runtime| {
            runtime.block_on(async {
                tokio::time::timeout(Duration::from_secs(5), portal::probe(&address))
                    .await
                    .ok()
                    .flatten()
            })
        });
    let Some(report) = report else {
        eprintln!("no stable running portal");
        std::process::exit(77);
    };
    println!(
        "{}",
        serde_json::to_string(&report).expect("Boolean fields only")
    );
}

#[cfg(target_os = "linux")]
mod portal {
    use serde::Serialize;
    use std::time::Duration;
    use zbus::{
        Connection, Proxy,
        names::OwnedUniqueName,
        proxy::{CacheProperties, MethodFlags},
        zvariant::OwnedValue,
    };

    const NAME: &str = "org.freedesktop.portal.Desktop";
    const PATH: &str = "/org/freedesktop/portal/desktop";

    // Never let a session probe choose a fallback bus, TCP or an external process.
    pub(super) fn local_address(address: &str) -> bool {
        use zbus::address::{Address, Transport, transport::UnixSocket};
        if address.contains(';') {
            return false;
        }
        let Ok(parsed) = address.parse::<Address>() else {
            return false;
        };
        let Transport::Unix(unix) = parsed.transport() else {
            return false;
        };
        match unix.path() {
            UnixSocket::File(path) => path.is_absolute(),
            UnixSocket::Abstract(name) => !name.is_empty(),
            _ => false,
        }
    }

    #[derive(Clone, Copy, Serialize)]
    #[serde(rename_all = "snake_case")]
    enum Status {
        Read,
        Missing,
        ReadDenied,
        InvalidArgs,
        Timeout,
        Invalid,
        Unavailable,
    }

    #[derive(Serialize)]
    pub(super) struct Report {
        source_status: Status,
        device_status: Status,
        #[serde(flatten)]
        advertised: Advertised,
    }

    #[derive(Debug, PartialEq, Serialize)]
    struct Advertised {
        window: Option<bool>,
        monitor: Option<bool>,
        virtual_monitor: Option<bool>,
        pointer: Option<bool>,
        keyboard: Option<bool>,
        touchscreen: Option<bool>,
    }

    fn advertised(sources: Option<u32>, devices: Option<u32>) -> Advertised {
        let source = |bit: u32| sources.map(|mask| mask & bit != 0);
        let device = |bit: u32| devices.map(|mask| mask & bit != 0);
        Advertised {
            window: source(2),
            monitor: source(1),
            virtual_monitor: source(4),
            pointer: device(2),
            keyboard: device(1),
            touchscreen: device(4),
        }
    }

    async fn owner(bus: &Connection) -> Option<OwnedUniqueName> {
        bus.call_method(
            Some("org.freedesktop.DBus"),
            "/org/freedesktop/DBus",
            Some("org.freedesktop.DBus"),
            "GetNameOwner",
            &NAME,
        )
        .await
        .ok()?
        .body()
        .deserialize()
        .ok()
    }

    fn classify(error: zbus::Error) -> Status {
        let zbus::Error::MethodError(name, _, _) = error else {
            return Status::Unavailable;
        };
        match name.as_str() {
            "org.freedesktop.DBus.Error.UnknownInterface"
            | "org.freedesktop.DBus.Error.UnknownProperty"
            | "org.freedesktop.DBus.Error.UnknownMethod" => Status::Missing,
            "org.freedesktop.DBus.Error.AccessDenied"
            | "org.freedesktop.portal.Error.NotAllowed" => Status::ReadDenied,
            // GDBus can use this for an absent interface. Do not try to
            // distinguish it by parsing an untrusted localized error message.
            "org.freedesktop.DBus.Error.InvalidArgs" => Status::InvalidArgs,
            _ => Status::Unavailable,
        }
    }

    async fn mask(properties: &Proxy<'_>, interface: &str, key: &str) -> Result<u32, Status> {
        // Give each interface its own budget. A missing or unresponsive
        // RemoteDesktop property says nothing about ScreenCast, or vice versa.
        let value: OwnedValue = tokio::time::timeout(
            Duration::from_secs(1),
            properties.call_with_flags("Get", MethodFlags::NoAutoStart.into(), &(interface, key)),
        )
        .await
        .map_err(|_| Status::Timeout)?
        .map_err(classify)?
        .ok_or(Status::Unavailable)?;
        value.try_into().map_err(|_| Status::Invalid)
    }

    pub(super) async fn probe(address: &str) -> Option<Report> {
        let bus = zbus::connection::Builder::address(address)
            .ok()?
            .build()
            .await
            .ok()?;
        let original = owner(&bus).await?;
        let properties: Proxy = zbus::proxy::Builder::new(&bus)
            .destination(original.clone())
            .ok()?
            .path(PATH)
            .ok()?
            .interface("org.freedesktop.DBus.Properties")
            .ok()?
            .cache_properties(CacheProperties::No)
            .build()
            .await
            .ok()?;
        let sources = mask(
            &properties,
            "org.freedesktop.portal.ScreenCast",
            "AvailableSourceTypes",
        )
        .await;
        let devices = mask(
            &properties,
            "org.freedesktop.portal.RemoteDesktop",
            "AvailableDeviceTypes",
        )
        .await;
        (owner(&bus).await? == original).then(|| Report {
            source_status: sources.err().unwrap_or(Status::Read),
            device_status: devices.err().unwrap_or(Status::Read),
            advertised: advertised(sources.ok(), devices.ok()),
        })
    }

    #[cfg(test)]
    mod tests {
        use super::*;

        #[test]
        fn source_and_device_masks_are_independent() {
            for sources in 0..8 {
                for devices in 0..8 {
                    let result = advertised(Some(sources), Some(devices));
                    assert_eq!(result.monitor, Some(sources & 1 != 0));
                    assert_eq!(result.window, Some(sources & 2 != 0));
                    assert_eq!(result.virtual_monitor, Some(sources & 4 != 0));
                    assert_eq!(result.keyboard, Some(devices & 1 != 0));
                    assert_eq!(result.pointer, Some(devices & 2 != 0));
                    assert_eq!(result.touchscreen, Some(devices & 4 != 0));
                    assert_eq!(
                        result,
                        advertised(Some(sources | 8), Some(devices | 0x80000000))
                    );
                }
            }
        }

        #[test]
        fn missing_is_distinct_from_zero() {
            for (sources, devices, window, pointer) in [
                (Some(2), Some(0), Some(true), Some(false)),
                (Some(2), None, Some(true), None),
                (None, Some(2), None, Some(true)),
                (Some(0), Some(2), Some(false), Some(true)),
                (None, None, None, None),
            ] {
                let result = advertised(sources, devices);
                assert_eq!((result.window, result.pointer), (window, pointer));
            }
        }

        #[test]
        fn require_a_single_local_address() {
            for input in [
                "unix:path=/tmp/bus",
                "unix:abstract=fixture,guid=0123456789abcdef0123456789abcdef",
            ] {
                assert!(local_address(input));
            }
            for input in [
                "",
                "unix:path=relative",
                "unix:abstract=",
                "unixexec:path=/bin/false",
                "tcp:host=example",
                "unix:path=/tmp/bus;unix:path=/tmp/other",
            ] {
                assert!(!local_address(input));
            }
        }
    }
}
