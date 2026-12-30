//! Disposable Wayland fixture. Configure a window source, then explicitly
//! close before a chooser, grant or stream could be started.
#[cfg(not(target_os = "linux"))]
fn main() {
    std::process::exit(77);
}

#[cfg(target_os = "linux")]
fn main() {
    use std::{env, time::Duration};
    use zbus::address::{Address, Transport, transport::UnixSocket};

    let address = env::var("DBUS_SESSION_BUS_ADDRESS").unwrap_or_default();
    if !env::args_os().skip(1).eq(["--configure-window-only"])
        || env::var("XDG_SESSION_TYPE").as_deref() != Ok("wayland")
        || env::var_os("DISPLAY").is_some()
        || !env::var("WAYLAND_DISPLAY").is_ok_and(|display| !display.is_empty())
        || address.contains(';')
        || !address.parse::<Address>().is_ok_and(|a| matches!(a.transport(),
            Transport::Unix(unix) if matches!(unix.path(), UnixSocket::File(path) if path.is_absolute())))
    {
        eprintln!("requires --configure-window-only on a disposable native Wayland session");
        std::process::exit(2);
    }
    let success = tokio::runtime::Builder::new_current_thread()
        .enable_all()
        .build()
        .is_ok_and(|runtime| {
            runtime.block_on(async {
                matches!(
                    tokio::time::timeout(Duration::from_secs(10), window::exercise(&address)).await,
                    Ok(Ok(()))
                )
            })
        });
    if !success {
        eprintln!("window source setup or closure unverified");
        std::process::exit(77);
    }
    println!(r#"{{"configured_window":true,"closed":true,"started":false}}"#);
}

#[cfg(target_os = "linux")]
mod window {
    use serde::{
        Deserialize, Deserializer,
        de::{Error, MapAccess, Visitor},
    };
    use std::{collections::HashMap, fmt, future::poll_fn, pin::Pin, task::Poll, time::Duration};
    use tokio::time::timeout;
    use zbus::{
        Connection, MatchRule, MessageStream, Proxy,
        export::futures_core::Stream,
        names::OwnedUniqueName,
        proxy::{CacheProperties, MethodFlags},
        zvariant::{OwnedObjectPath, OwnedValue, Signature, Type, Value},
    };

    const PORTAL: &str = "org.freedesktop.portal.Desktop";
    const ROOT: &str = "/org/freedesktop/portal/desktop";
    const SCREEN: &str = "org.freedesktop.portal.ScreenCast";
    const SESSION: &str = "org.freedesktop.portal.Session";
    const REQUEST: &str = "org.freedesktop.portal.Request";
    const PROPS: &str = "org.freedesktop.DBus.Properties";
    const DBUS: &str = "org.freedesktop.DBus";
    const DBUS_PATH: &str = "/org/freedesktop/DBus";

    // Do not accept duplicate handles, restore tokens, streams or extra fields.
    struct Details(Option<String>);

    impl Type for Details {
        const SIGNATURE: &'static Signature = <HashMap<String, OwnedValue>>::SIGNATURE;
    }

    impl<'de> Deserialize<'de> for Details {
        fn deserialize<D: Deserializer<'de>>(d: D) -> Result<Self, D::Error> {
            struct Fields;
            impl<'de> Visitor<'de> for Fields {
                type Value = Details;
                fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
                    f.write_str("empty results or one session handle")
                }
                fn visit_map<A: MapAccess<'de>>(self, mut map: A) -> Result<Details, A::Error> {
                    let Some(key) = map.next_key::<String>()? else {
                        return Ok(Details(None));
                    };
                    if key != "session_handle" {
                        return Err(A::Error::custom("unexpected field"));
                    }
                    let value = String::try_from(map.next_value::<OwnedValue>()?)
                        .map_err(A::Error::custom)?;
                    if map.next_key::<String>()?.is_some() {
                        return Err(A::Error::custom("extra result"));
                    }
                    Ok(Details(Some(value)))
                }
            }
            d.deserialize_map(Fields)
        }
    }

    fn token() -> zbus::Result<String> {
        let mut bytes = [0; 16];
        getrandom::fill(&mut bytes).map_err(|_| zbus::Error::Failure("entropy".into()))?;
        Ok(format!("talos{:032x}", u128::from_ne_bytes(bytes)))
    }

    fn require(ok: bool) -> zbus::Result<()> {
        ok.then_some(())
            .ok_or_else(|| zbus::Error::Failure("unverified session".into()))
    }

    async fn owner(bus: &Connection) -> zbus::Result<OwnedUniqueName> {
        bus.call_method(Some(DBUS), DBUS_PATH, Some(DBUS), "GetNameOwner", &PORTAL)
            .await?
            .body()
            .deserialize()
    }

    async fn quiet(stream: &mut MessageStream) -> zbus::Result<()> {
        poll_fn(|cx| Poll::Ready(require(Pin::new(&mut *stream).poll_next(cx).is_pending()))).await
    }

    struct Portal {
        bus: Connection,
        owner: OwnedUniqueName,
        changes: MessageStream,
        prefix: String,
    }

    impl Portal {
        async fn connect(address: &str) -> zbus::Result<Self> {
            let bus = zbus::connection::Builder::address(address)?.build().await?;
            let rule = MatchRule::builder()
                .msg_type(zbus::message::Type::Signal)
                .sender(DBUS)?
                .path(DBUS_PATH)?
                .interface(DBUS)?
                .member("NameOwnerChanged")?
                .add_arg(PORTAL)?
                .build();
            let changes = MessageStream::for_match_rule(rule, &bus, Some(4)).await?;
            let owner = owner(&bus).await?;
            let sender = bus.unique_name().ok_or(zbus::Error::MissingField)?;
            let prefix = sender.as_str().trim_start_matches(':').replace('.', "_");
            Ok(Self {
                bus,
                owner,
                changes,
                prefix,
            })
        }

        async fn stable(&mut self) -> zbus::Result<()> {
            require(owner(&self.bus).await? == self.owner)?;
            quiet(&mut self.changes).await
        }

        async fn proxy(&self, path: &str, iface: &'static str) -> zbus::Result<Proxy<'static>> {
            zbus::proxy::Builder::new(&self.bus)
                .destination(self.owner.clone())?
                .path(path.to_owned())?
                .interface(iface)?
                .cache_properties(CacheProperties::No)
                .build()
                .await
        }

        async fn property(&self, path: &str, iface: &str, key: &str) -> zbus::Result<u32> {
            let value: Option<OwnedValue> = self
                .proxy(path, PROPS)
                .await?
                .call_with_flags("Get", MethodFlags::NoAutoStart.into(), &(iface, key))
                .await?;
            Ok(u32::try_from(value.ok_or(zbus::Error::MissingField)?)?)
        }

        async fn watch(
            &self,
            path: &str,
            iface: &str,
            member: &str,
        ) -> zbus::Result<MessageStream> {
            let rule = MatchRule::builder()
                .msg_type(zbus::message::Type::Signal)
                .sender(self.owner.as_str())?
                .path(path)?
                .interface(iface)?
                .member(member)?
                .build();
            MessageStream::for_match_rule(rule, &self.bus, Some(4)).await
        }

        async fn request(
            &mut self,
            session: &OwnedObjectPath,
            create: Option<&str>,
        ) -> zbus::Result<MessageStream> {
            let handle = token()?;
            let path = format!("{ROOT}/request/{}/{handle}", self.prefix);
            let mut response = self.watch(&path, REQUEST, "Response").await?;
            let screen = self.proxy(ROOT, SCREEN).await?;
            self.stable().await?;
            let flags = MethodFlags::NoAutoStart.into();
            let mut options = HashMap::from([("handle_token", Value::from(handle.as_str()))]);
            let returned: Option<OwnedObjectPath> = if let Some(token) = create {
                options.insert("session_handle_token", Value::from(token));
                screen
                    .call_with_flags("CreateSession", flags, &options)
                    .await?
            } else {
                options.extend([
                    ("types", Value::from(2u32)),
                    ("multiple", Value::from(false)),
                    ("cursor_mode", Value::from(1u32)),
                    ("persist_mode", Value::from(0u32)),
                ]);
                screen
                    .call_with_flags("SelectSources", flags, &(session, options))
                    .await?
            };
            require(returned.is_some_and(|p| p.as_str() == path))?;
            let signal = poll_fn(|cx| Pin::new(&mut response).poll_next(cx))
                .await
                .ok_or(zbus::Error::MissingField)??;
            require(
                signal.header().destination().map(|d| d.as_str())
                    == self.bus.unique_name().map(|n| n.as_str()),
            )?;
            let (code, details): (u32, Details) = signal.body().deserialize()?;
            require(code == 0 && details.0.as_deref() == create.map(|_| session.as_str()))?;
            self.stable().await?;
            quiet(&mut response).await?;
            Ok(response)
        }
    }

    pub(super) async fn exercise(address: &str) -> zbus::Result<()> {
        let (mut portal, token, session, mut closed, handle) =
            timeout(Duration::from_secs(3), async {
                let portal = Portal::connect(address).await?;
                require(
                    portal
                        .property(ROOT, SCREEN, "AvailableSourceTypes")
                        .await?
                        & 2
                        != 0,
                )?;
                require(portal.property(ROOT, SCREEN, "version").await? >= 4)?;
                require(
                    portal
                        .property(ROOT, SCREEN, "AvailableCursorModes")
                        .await?
                        & 1
                        != 0,
                )?;
                let token = token()?;
                let session =
                    OwnedObjectPath::try_from(format!("{ROOT}/session/{}/{token}", portal.prefix))?;
                let closed = portal.watch(session.as_str(), SESSION, "Closed").await?;
                let handle = portal.proxy(session.as_str(), SESSION).await?;
                Ok::<_, zbus::Error>((portal, token, session, closed, handle))
            })
            .await
            .map_err(|_| zbus::Error::MissingField)??;
        // Reserve time for Close even after a denied or unresponsive request.
        // Never use an object path supplied by a mismatched response.
        let setup = timeout(Duration::from_secs(4), async {
            let mut created = portal.request(&session, Some(&token)).await?;
            portal
                .property(session.as_str(), SESSION, "version")
                .await?;
            quiet(&mut closed).await?;
            let mut selected = portal.request(&session, None).await?;
            portal
                .property(session.as_str(), SESSION, "version")
                .await?;
            portal.stable().await?;
            quiet(&mut created).await?;
            quiet(&mut selected).await?;
            quiet(&mut closed).await?;
            Ok::<_, zbus::Error>((created, selected))
        })
        .await;
        let done: Option<()> = handle
            .call_with_flags("Close", MethodFlags::NoAutoStart.into(), &())
            .await?;
        require(done.is_some())?;
        let (mut created, mut selected) = setup.map_err(|_| zbus::Error::MissingField)??;
        require(
            matches!(portal.property(session.as_str(), SESSION, "version").await,
            Err(zbus::Error::MethodError(name, _, _)) if name.as_str() == "org.freedesktop.DBus.Error.UnknownMethod"),
        )?;
        portal.stable().await?;
        quiet(&mut created).await?;
        quiet(&mut selected).await?;
        quiet(&mut closed).await
    }
}
