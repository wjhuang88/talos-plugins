use crate::{
    Browser, Control, Error, Result,
    domain::{Command, Failure},
    fixture,
};
use serde_json::{Value, json};
use std::{
    path::{Path, PathBuf},
    time::{Duration, Instant},
};

/// One local, disposable fixture. The caller supplies only a normalized
/// command after admission. There is no way to select a live profile.
pub struct Driver {
    path: PathBuf,
    browser: Option<Browser>,
    ended: bool,
    #[cfg(test)]
    witness: Option<Value>,
}
impl Driver {
    pub fn new(path: &Path) -> Self {
        Self {
            path: path.to_owned(),
            browser: None,
            ended: false,
            #[cfg(test)]
            witness: None,
        }
    }

    /// Returns a closed BrowserOutput. Never echoes the request or CDP errors.
    pub fn request(&mut self, raw: &[u8]) -> Value {
        self.request_until(raw, Instant::now() + Duration::from_secs(20), || false)
    }

    /// The same cutoff covers lazy launch and every CDP step. The callback
    /// must be nonblocking. Cancellation irrevocably ends the session.
    pub fn request_until(
        &mut self,
        raw: &[u8],
        deadline: Instant,
        cancelled: fn() -> bool,
    ) -> Value {
        let parsed = Command::parse(raw);
        let control = Control {
            deadline,
            cancelled,
        };
        if self.ended || control.budget().is_err() {
            let operation = parsed.as_ref().ok().map(Command::operation);
            self.ended = true;
            self.browser.take();
            return Failure::new(operation, "ContextUnavailable").output();
        }
        let command = match parsed {
            Ok(cmd) => cmd,
            Err(f) => return f.output(),
        };
        let operation = Some(command.operation());
        if self.browser.is_none() && matches!(command, Command::Tabs) {
            match Browser::launch_with(&self.path, control) {
                Ok(browser) => self.browser = Some(browser),
                Err(_) => {
                    self.ended = true;
                    return Failure::new(operation, "ContextUnavailable").output();
                }
            }
        }
        let Some(browser) = self.browser.as_mut() else {
            return Failure::new(operation, "InvalidReference").output();
        };
        browser.pipe.control = control;
        let result = browser.execute(command);
        #[cfg(feature = "qualification")]
        browser.observe_qualification(operation, &result);
        // Recheck after building the projection, including early refusals.
        // Never release a late success to the caller.
        let result = match (result, control.budget()) {
            (Ok(_), Err(_)) if operation == Some("click") => Err(Error::Indeterminate),
            (Err(Error::Indeterminate), _) => Err(Error::Indeterminate),
            (_, Err(error)) => Err(error),
            (outcome, Ok(_)) => outcome,
        };
        #[cfg(test)]
        if (browser.drop_mutation_reply || browser.cancel_after_effect)
            && result == Err(Error::Indeterminate)
        {
            // The witness is confined to this test process. It cannot issue
            // another application request or release the suppressed reply.
            browser.pipe.control.cancelled = || false;
            self.witness = Some(tests::counts(browser, 0));
        }
        match result {
            Ok(value) => value,
            Err(Error::StaleElement) => Failure::new(operation, "StaleElementReference").output(),
            Err(Error::Refused) => Failure::new(operation, "InvalidReference").output(),
            Err(e) => {
                self.ended = true;
                self.browser.take();
                let code = match e {
                    Error::Indeterminate => "IndeterminateExecution",
                    Error::Limit => "ResourceLimit",
                    _ => "ContextUnavailable",
                };
                Failure::new(operation, code).output()
            }
        }
    }

    /// A terminal reply must be the last application response on this pipe.
    pub fn ended(&self) -> bool {
        self.ended
    }

    pub fn close(self) -> Result<()> {
        self.close_until(Instant::now() + Duration::from_secs(3))
    }

    pub fn close_until(mut self, deadline: Instant) -> Result<()> {
        if let Some(browser) = self.browser.take() {
            browser.close_with(Control {
                deadline,
                cancelled: || false,
            })?;
        }
        Ok(())
    }
}

impl Browser {
    fn resolve(&self, frame: &str) -> Result<usize> {
        if !self.discovered {
            return Err(Error::Refused);
        }
        self.documents
            .iter()
            .position(|d| d.token == frame)
            .ok_or(Error::Refused)
    }

    fn execute(&mut self, command: Command) -> Result<Value> {
        match &command {
            Command::Tabs => (),
            Command::Frames { tab }
            | Command::Snapshot { tab, .. }
            | Command::Read { tab, .. }
            | Command::Click { tab, .. }
                if self.tab == *tab && self.listed => {}
            _ => return Err(Error::Refused),
        }
        self.verify_documents()?;
        let output = match command {
            Command::Tabs => {
                self.listed = true;
                json!({"kind":"Tabs","entries":[{"tabRef":self.tab,"origin":fixture::ORIGIN}],"truncated":false})
            }
            Command::Frames { .. } => {
                self.discovered = true;
                let entries: Vec<_> = self
                    .documents
                    .iter()
                    .enumerate()
                    .map(|(i, doc)| {
                        json!({
                            "frameRef":doc.token,"origin":doc.origin,"readiness":"Ready",
                            "parentFrameRef":(i!=0).then_some(&self.documents[0].token)
                        })
                    })
                    .collect();
                json!({"kind":"Frames","entries":entries,"truncated":false})
            }
            Command::Click {
                frame,
                snapshot,
                element,
                ..
            } => {
                return self.click(self.resolve(&frame)?, &snapshot, &element);
            }
            Command::Snapshot { frame, .. } => self.snapshot(self.resolve(&frame)?)?,
            Command::Read { frame, .. } => self.read(self.resolve(&frame)?)?,
        };
        self.verify_documents()?;
        Ok(output)
    }
}

#[cfg(test)]
#[path = "effects.rs"]
mod tests;
