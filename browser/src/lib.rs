//! Private, disposable Chromium fixture executor for Talos Browser v2.
#![deny(unsafe_op_in_unsafe_fn)]

#[cfg(not(all(target_os = "linux", target_arch = "x86_64")))]
compile_error!("The local Browser experiment requires Linux x86_64.");

mod document;
mod domain;
mod driver;
mod fixture;
pub use domain::DOMAIN;
pub use driver::Driver;
pub use launch::fixture_path;
mod launch;
mod pipe;
#[cfg(feature = "qualification")]
mod qualification;

use launch::Process;
use pipe::{Control, Pipe};
use serde_json::{Value, json};
#[cfg(test)]
use std::time::Duration;
use std::{
    collections::HashSet,
    io::{self, Read},
    path::Path,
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
    StaleElement,
    Indeterminate,
    Cancelled,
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

struct Browser {
    #[cfg(feature = "qualification")]
    evidence: qualification::Evidence,
    process: Process,
    pipe: Pipe,
    session: String,
    #[cfg(test)]
    version: String,
    page: String,
    document: String,
    documents: Vec<document::Document>,
    tab: String,
    listed: bool,
    discovered: bool,
    issued: HashSet<String>,
    #[cfg(test)]
    drop_mutation_reply: bool,
    #[cfg(test)]
    cancel_after_effect: bool,
    #[cfg(test)]
    expire_observation: bool,
}

impl Browser {
    /// Launch a new isolated browser. Never attaches to an existing session.
    #[cfg(test)]
    fn launch(path: &Path) -> Result<Self> {
        Self::launch_with(path, Control::local(Duration::from_secs(20)))
    }

    fn launch_with(path: &Path, control: Control) -> Result<Self> {
        control.budget()?;
        let (process, socket) = Process::start(path)?;
        let mut pipe = Pipe::new(socket);
        pipe.control = control;
        let version = pipe.call(None, "Browser.getVersion", json!({}))?;
        let _product = version["product"]
            .as_str()
            .filter(|p| {
                p.len() <= 56
                    && p.strip_prefix("Chrome/").is_some_and(|v| {
                        !v.is_empty() && v.bytes().all(|b| b.is_ascii_digit() || b == b'.')
                    })
            })
            .ok_or(Error::Protocol)?;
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
            #[cfg(feature = "qualification")]
            evidence: qualification::Evidence::default(),
            process,
            pipe,
            session,
            #[cfg(test)]
            version: _product.to_owned(),
            page: id.to_owned(),
            document: String::new(),
            documents: Vec::new(),
            tab: String::new(),
            issued: HashSet::new(),
            #[cfg(test)]
            drop_mutation_reply: false,
            #[cfg(test)]
            cancel_after_effect: false,
            #[cfg(test)]
            expire_observation: false,
            listed: false,
            discovered: false,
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
        this.tab = this.mint()?;
        this.bind_documents()?;
        Ok(this)
    }

    fn mint(&mut self) -> Result<String> {
        if self.issued.len() >= 256 {
            return Err(Error::Limit);
        }
        let mut bytes = [0u8; 16];
        std::fs::File::open("/dev/urandom")?.read_exact(&mut bytes)?;
        let token = format!("{:032x}", u128::from_le_bytes(bytes));
        if bytes == [0; 16] || !self.issued.insert(token.clone()) {
            return Err(Error::Context);
        }
        Ok(token)
    }

    fn call(&mut self, method: &str, params: Value) -> Result<Value> {
        self.pipe.call(Some(&self.session), method, params)
    }

    /// Request a clean exit and wait for the namespace supervisor.
    #[cfg(test)]
    fn close(self) -> Result<()> {
        self.close_with(Control::local(Duration::from_secs(3)))
    }

    fn close_with(mut self, control: Control) -> Result<()> {
        self.pipe.control = control;
        self.pipe.call(None, "Browser.close", json!({}))?;
        self.process.finish(control)
    }
}

#[cfg(test)]
mod teardown;

#[cfg(test)]
mod probe;
