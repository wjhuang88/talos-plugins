//! Private, disposable Chromium fixture executor for Talos Browser v2.
#![deny(unsafe_op_in_unsafe_fn)]

#[cfg(not(all(target_os = "linux", target_arch = "x86_64")))]
compile_error!("The local Browser experiment requires Linux x86_64.");

mod fixture;
mod launch;
mod pipe;

use launch::Process;
use pipe::Pipe;
use serde_json::{Value, json};
use std::{
    io,
    path::Path,
    time::{Duration, Instant},
};

/// Failures omit peer messages, profile paths and page data.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    Installation,
    Transport,
    Protocol,
    Limit,
    Timeout,
    Shutdown,
    Context,
    Refused,
}

pub type Result<T> = std::result::Result<T, Error>;
impl From<io::Error> for Error {
    fn from(e: io::Error) -> Self {
        match e.kind() {
            io::ErrorKind::TimedOut | io::ErrorKind::WouldBlock => Self::Timeout,
            _ => Self::Transport,
        }
    }
}

pub struct Browser {
    process: Process,
    pipe: Pipe,
    session: String,
    version: String,
    page: String,
    document: String,
}

impl Browser {
    /// Launch a new isolated browser. Never attaches to an existing session.
    pub fn launch(path: &Path) -> Result<Self> {
        let (process, socket) = Process::start(path)?;
        let mut pipe = Pipe::new(socket);
        let version = pipe.call(None, "Browser.getVersion", json!({}))?;
        let version = version["product"]
            .as_str()
            .filter(|p| {
                p.len() <= 56
                    && p.strip_prefix("Chrome/").is_some_and(|v| {
                        !v.is_empty() && v.bytes().all(|b| b.is_ascii_digit() || b == b'.')
                    })
            })
            .ok_or(Error::Protocol)?
            .to_owned();
        let targets = pipe.call(None, "Target.getTargets", json!({}))?;
        let mut pages = targets["targetInfos"]
            .as_array()
            .ok_or(Error::Protocol)?
            .iter()
            .filter(|p| p["type"] == "page");
        let page = pages.next().ok_or(Error::Context)?;
        if pages.next().is_some() || page["url"] != "about:blank" {
            return Err(Error::Context);
        }
        let id = page["targetId"].as_str().ok_or(Error::Protocol)?;
        let attached = pipe.call(
            None,
            "Target.attachToTarget",
            json!({"targetId":id,"flatten":true}),
        )?;
        let session = attached["sessionId"]
            .as_str()
            .ok_or(Error::Protocol)?
            .to_owned();
        pipe.bind(&session)?;
        let mut this = Self {
            process,
            pipe,
            session,
            version,
            page: id.to_owned(),
            document: String::new(),
        };
        this.call("Page.enable", json!({}))?;
        this.call("Page.setLifecycleEventsEnabled", json!({"enabled":true}))?;
        this.call(
            "Fetch.enable",
            json!({"patterns":[{"urlPattern":"*","requestStage":"Request"}]}),
        )?;
        let nav = this.call("Page.navigate", json!({"url":fixture::ROOT}))?;
        if nav.get("errorText").is_some() {
            return Err(Error::Context);
        }
        if nav["frameId"] != this.page {
            return Err(Error::Context);
        }
        this.document = nav["loaderId"]
            .as_str()
            .filter(|s| !s.is_empty() && s.len() <= 128)
            .ok_or(Error::Context)?
            .to_owned();
        this.pipe
            .wait_for_load(&this.session, &this.page, &this.document)?;
        this.verify_root()?;
        Ok(this)
    }

    fn verify_root(&mut self) -> Result<()> {
        let tree = self.call("Page.getFrameTree", json!({}))?;
        let root = &tree["frameTree"]["frame"];
        if root["id"] != self.page
            || root["loaderId"] != self.document
            || root["url"] != fixture::ROOT
            || root.get("parentId").is_some()
            || root.get("unreachableUrl").is_some()
            || root["securityOrigin"] != fixture::ORIGIN
        {
            return Err(Error::Context);
        }
        Ok(())
    }

    fn call(&mut self, method: &str, params: Value) -> Result<Value> {
        self.pipe.call(Some(&self.session), method, params)
    }

    pub fn version(&self) -> &str {
        &self.version
    }

    /// Request a clean exit and wait for the namespace supervisor.
    pub fn close(mut self) -> Result<()> {
        self.pipe.deadline = Instant::now() + Duration::from_secs(3);
        self.pipe.call(None, "Browser.close", json!({}))?;
        self.process.finish()
    }
}

#[cfg(test)]
mod teardown;
