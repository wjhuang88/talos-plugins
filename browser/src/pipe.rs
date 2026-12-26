use crate::{Error, Result, fixture};
use serde_json::{Value, json};
use std::{
    collections::HashMap,
    io::{BufRead, BufReader, Write},
    os::unix::net::UnixStream,
    time::{Duration, Instant},
};

#[derive(Clone, Copy)]
pub(crate) struct Control {
    pub(crate) deadline: Instant,
    pub(crate) cancelled: fn() -> bool,
}
impl Control {
    pub(crate) fn local(duration: Duration) -> Self {
        Self {
            deadline: Instant::now() + duration,
            cancelled: || false,
        }
    }
    pub(crate) fn budget(self) -> Result<Duration> {
        if (self.cancelled)() {
            return Err(Error::Cancelled);
        }
        self.deadline
            .checked_duration_since(Instant::now())
            .filter(|d| !d.is_zero())
            .ok_or(Error::Timeout)
    }
}

const MAX: usize = 1024 * 1024;
pub(crate) struct Pipe {
    socket: BufReader<UnixStream>,
    pub(crate) control: Control,
    last_send: u64,
    #[cfg(any(test, feature = "qualification"))]
    pub(crate) traffic: Vec<(&'static str, String)>,
    #[cfg(test)]
    pub(crate) redirect: bool,
    next: u64,
    page_session: Option<String>,
    pending: HashMap<u64, String>,
    loaded: Vec<(String, String)>,
    failed: bool,
    watching: bool,
    pub(crate) changed: bool,
}
impl Pipe {
    pub(crate) fn new(socket: UnixStream) -> Self {
        Self {
            socket: BufReader::new(socket),
            control: Control::local(Duration::from_secs(20)),
            last_send: 0,
            #[cfg(any(test, feature = "qualification"))]
            traffic: Vec::new(),
            #[cfg(test)]
            redirect: false,
            next: 0,
            page_session: None,
            pending: HashMap::new(),
            loaded: Vec::new(),
            failed: false,
            watching: false,
            changed: false,
        }
    }
    // The page continues producing events during browser-level commands.
    // Responses, unlike events, must match the individual command's scope.
    pub(crate) fn bind(&mut self, session: &str) -> Result<()> {
        if self.page_session.is_some() || session.is_empty() || session.len() > 128 {
            return Err(Error::Protocol);
        }
        self.page_session = Some(session.to_owned());
        Ok(())
    }

    pub(crate) fn observe_changes(&mut self) {
        self.watching = true;
    }

    #[cfg(test)]
    pub(crate) fn sent(&self) -> u64 {
        self.next
    }

    pub(crate) fn last_send(&self) -> u64 {
        self.last_send
    }
    fn budget(&self) -> Result<Duration> {
        self.control.budget()
    }
    fn send(&mut self, session: Option<&str>, method: &str, params: Value) -> Result<u64> {
        self.next = self.next.checked_add(1).ok_or(Error::Limit)?;
        let mut frame = json!({"id":self.next,"method":method,"params":params});
        if let Some(s) = session {
            frame["sessionId"] = s.into();
        }
        let mut bytes = serde_json::to_vec(&frame).map_err(|_| Error::Protocol)?;
        if bytes.len() > MAX {
            return Err(Error::Limit);
        }
        bytes.push(0);
        let mut rest = bytes.as_slice();
        while !rest.is_empty() {
            self.socket
                .get_ref()
                .set_write_timeout(Some(self.budget()?.min(Duration::from_millis(50))))?;
            // A write attempt may have reached Chromium. A prior cancellation
            // without an attempted write has a known non-execution outcome.
            self.budget()?;
            self.last_send = self.next;
            let n = match self.socket.get_mut().write(rest) {
                Err(e)
                    if matches!(
                        e.kind(),
                        std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut
                    ) =>
                {
                    continue;
                }
                result => result?,
            };
            if n == 0 {
                return Err(Error::Transport);
            }
            rest = &rest[n..];
        }
        Ok(self.next)
    }
    fn read(&mut self) -> Result<Value> {
        let mut bytes = Vec::new();
        loop {
            self.socket
                .get_ref()
                .set_read_timeout(Some(self.budget()?.min(Duration::from_millis(50))))?;
            let data = match self.socket.fill_buf() {
                Err(e)
                    if matches!(
                        e.kind(),
                        std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut
                    ) =>
                {
                    continue;
                }
                result => result?,
            };
            if data.is_empty() {
                return Err(Error::Transport);
            }
            let n = data.iter().position(|b| *b == 0);
            let len = n.unwrap_or(data.len());
            if bytes.len() + len > MAX {
                return Err(Error::Limit);
            }
            bytes.extend_from_slice(&data[..len]);
            self.socket.consume(len + usize::from(n.is_some()));
            if n.is_some() {
                break;
            }
        }
        serde_json::from_slice(&bytes).map_err(|_| Error::Protocol)
    }
    fn receive(
        &mut self,
        session: Option<&str>,
        expected: Option<u64>,
        load: Option<(&str, &str)>,
    ) -> Result<Value> {
        for _ in 0..1024 {
            if self.pending.is_empty()
                && load.is_some_and(|(frame, loader)| {
                    self.loaded.iter().any(|(f, l)| f == frame && l == loader)
                })
            {
                return Ok(Value::Null);
            }
            let mut msg = self.read()?;
            self.budget()?;
            let source = msg
                .get("sessionId")
                .map(|v| v.as_str().ok_or(Error::Protocol))
                .transpose()?;
            if let Some(id) = msg.get("id") {
                let id = id.as_u64().ok_or(Error::Protocol)?;
                if msg.get("error").is_some() || !msg["result"].is_object() {
                    return Err(Error::Protocol);
                }
                if let Some(target) = self.pending.remove(&id) {
                    if source != Some(target.as_str()) {
                        return Err(Error::Protocol);
                    }
                    continue;
                }
                if expected != Some(id) || source != session {
                    return Err(Error::Protocol);
                }
                return Ok(msg["result"].take());
            }
            match msg["method"].as_str().ok_or(Error::Protocol)? {
                "Target.detachedFromTarget" | "Inspector.detached" | "Inspector.targetCrashed" => {
                    return Err(Error::Context);
                }
                "Target.targetCreated"
                | "Target.targetDestroyed"
                | "Target.targetCrashed"
                | "Page.frameNavigated"
                | "Page.frameDetached"
                | "Page.frameAttached"
                | "Page.navigatedWithinDocument"
                | "Page.frameStartedNavigating"
                | "Page.frameRequestedNavigation"
                | "Page.documentOpened"
                    if self.watching =>
                {
                    self.changed = true
                }
                "Page.lifecycleEvent" if msg["params"]["name"] == "load" => {
                    if self.loaded.len() >= 16
                        || source.is_none()
                        || source != self.page_session.as_deref()
                    {
                        return Err(Error::Protocol);
                    }
                    let field = |key: &str| {
                        msg["params"][key]
                            .as_str()
                            .filter(|s| !s.is_empty() && s.len() <= 128)
                            .map(str::to_owned)
                            .ok_or(Error::Protocol)
                    };
                    self.loaded.push((field("frameId")?, field("loaderId")?));
                }
                "Fetch.requestPaused" => {
                    if self.pending.len() >= 32
                        || source.is_none()
                        || source != self.page_session.as_deref()
                    {
                        return Err(Error::Protocol);
                    }
                    let (method, args) = fixture::respond(&msg["params"])?;
                    #[cfg(any(test, feature = "qualification"))]
                    let url = msg["params"]["request"]["url"].as_str().unwrap_or_default();
                    #[cfg(any(test, feature = "qualification"))]
                    self.traffic.push((method, url.to_string()));
                    #[cfg(test)]
                    let (method, args) = {
                        if self.redirect && url == fixture::ROOT {
                            (
                                "Fetch.fulfillRequest",
                                json!({
                                    "requestId":msg["params"]["requestId"],"responseCode":302,
                                    "responseHeaders":[{"name":"Location","value":"http://127.0.0.1:18082/blocked"}]
                                }),
                            )
                        } else {
                            (method, args)
                        }
                    };
                    let id = self.send(source, method, args)?;
                    self.pending
                        .insert(id, source.ok_or(Error::Protocol)?.to_owned());
                }
                _ => {}
            }
        }
        Err(Error::Limit)
    }
    pub(crate) fn wait_for_load(&mut self, session: &str, frame: &str, loader: &str) -> Result<()> {
        if self.failed {
            return Err(Error::Context);
        }
        self.failed = true;
        self.receive(Some(session), None, Some((frame, loader)))?;
        self.budget()?;
        self.failed = false;
        Ok(())
    }
    pub(crate) fn call(
        &mut self,
        session: Option<&str>,
        method: &str,
        params: Value,
    ) -> Result<Value> {
        if self.failed {
            return Err(Error::Context);
        }
        self.failed = true;
        let id = self.send(session, method, params)?;
        let result = self.receive(session, Some(id), None)?;
        self.budget()?;
        self.failed = false;
        Ok(result)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn pair() -> (Pipe, UnixStream) {
        let (a, b) = UnixStream::pair().unwrap();
        let mut pipe = Pipe::new(a);
        pipe.bind("page").unwrap();
        (pipe, b)
    }
    fn forward(peer: &mut UnixStream, msg: Value) {
        serde_json::to_writer(&mut *peer, &msg).unwrap();
        peer.write_all(&[0]).unwrap();
    }
    #[test]
    fn page_events_can_precede_the_browser_close_reply() {
        let (mut pipe, mut peer) = pair();
        forward(
            &mut peer,
            json!({"method":"Page.lifecycleEvent","sessionId":"page","params":{"name":"load","frameId":"root","loaderId":"doc"}}),
        );
        forward(
            &mut peer,
            json!({"method":"Fetch.requestPaused","sessionId":"page","params":{"requestId":"favicon"}}),
        );
        forward(&mut peer, json!({"id":2,"sessionId":"page","result":{}}));
        forward(&mut peer, json!({"id":1,"result":{}}));
        assert_eq!(pipe.call(None, "Browser.close", json!({})), Ok(json!({})));
        assert!(pipe.pending.is_empty());
    }

    #[test]
    fn bound_inbound_frames_and_events() {
        for input in [
            vec![b'x'; MAX + 1],
            b"{\"method\":\"Other\"}\0".repeat(1024),
        ] {
            let (mut pipe, mut peer) = pair();
            let task = std::thread::spawn(move || {
                let _ = peer.write_all(&input);
                let _ = peer.shutdown(std::net::Shutdown::Write);
                let _ = std::io::copy(&mut peer, &mut std::io::sink());
            });
            assert_eq!(
                pipe.call(None, "Browser.getVersion", json!({})),
                Err(Error::Limit)
            );
            drop(pipe);
            task.join().unwrap();
        }
    }

    #[test]
    fn response_and_fetch_require_exact_session_and_id() {
        for reply in [
            json!({"id":2,"sessionId":"other","result":{}}),
            json!({"id":1,"sessionId":"other","result":{}}),
            json!({"id":3,"sessionId":"page","result":{}}),
            json!({"id":1,"sessionId":"page","error":{}}),
        ] {
            let (mut pipe, mut peer) = pair();
            forward(
                &mut peer,
                json!({"method":"Fetch.requestPaused","sessionId":"page","params":{"requestId":"1"}}),
            );
            forward(&mut peer, reply);
            assert_eq!(
                pipe.call(Some("page"), "Page.navigate", json!({})),
                Err(Error::Protocol)
            );
            assert_eq!(
                pipe.call(None, "Browser.close", json!({})),
                Err(Error::Context)
            );
        }
    }

    #[test]
    fn cancel_during_a_blocked_read_or_write() {
        use std::sync::atomic::{AtomicBool, Ordering};
        static CANCEL: AtomicBool = AtomicBool::new(false);
        for block_write in [false, true] {
            let (mut pipe, mut peer) = pair();
            CANCEL.store(false, Ordering::SeqCst);
            pipe.control.cancelled = || CANCEL.load(Ordering::SeqCst);
            let deadline = Instant::now() + Duration::from_secs(3);
            pipe.control.deadline = deadline;
            let task = std::thread::spawn(move || {
                let mut byte = [0u8; 1];
                std::io::Read::read_exact(&mut peer, &mut byte).unwrap();
                CANCEL.store(true, Ordering::SeqCst);
                peer
            });
            let data = if block_write {
                json!({"a":"x".repeat(900_000)})
            } else {
                json!({})
            };
            assert_eq!(pipe.call(None, "Test", data), Err(Error::Cancelled));
            assert!(Instant::now() < deadline);
            assert_eq!(pipe.call(None, "Test", json!({})), Err(Error::Context));
            drop(task.join().unwrap());
        }
    }

    #[test]
    fn timeout_eof_and_malformed_frames_end_the_session() {
        for err in [Error::Timeout, Error::Transport, Error::Protocol] {
            let (mut pipe, mut peer) = pair();
            match err {
                Error::Timeout => {
                    pipe.control.deadline = Instant::now() + Duration::from_millis(10)
                }
                Error::Transport => peer.shutdown(std::net::Shutdown::Write).unwrap(),
                _ => peer.write_all(b"{\0").unwrap(),
            }
            assert_eq!(pipe.call(None, "Browser.getVersion", json!({})), Err(err));
            assert_eq!(
                pipe.call(None, "Browser.getVersion", json!({})),
                Err(Error::Context)
            );
        }
    }

    #[test]
    fn only_a_load_for_the_exact_navigation_counts() {
        for (frame, loader) in [("root", "blank"), ("child", "doc"), ("root", "doc")] {
            let (mut pipe, mut peer) = pair();
            forward(
                &mut peer,
                json!({"sessionId":"page","method":"Page.loadEventFired","params":{}}),
            );
            forward(
                &mut peer,
                json!({"sessionId":"page","method":"Page.lifecycleEvent","params":{"name":"load","frameId":frame,"loaderId":loader}}),
            );
            peer.shutdown(std::net::Shutdown::Write).unwrap();
            let ready = pipe.wait_for_load("page", "root", "doc");
            if (frame, loader) == ("root", "doc") {
                assert!(ready.is_ok());
            } else {
                assert_eq!(ready, Err(Error::Transport));
                assert_eq!(
                    pipe.call(None, "Browser.getVersion", json!({})),
                    Err(Error::Context)
                );
            }
        }
    }
}
