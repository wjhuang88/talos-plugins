use crate::{
    Browser, Error, Result,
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
        let command = match Command::parse(raw) {
            Ok(cmd) => cmd,
            Err(f) => return f.output(),
        };
        let operation = Some(command.operation());
        if self.ended {
            return Failure::new(operation, "ContextUnavailable").output();
        }
        let deadline = Instant::now() + Duration::from_secs(20);
        if self.browser.is_none() && matches!(command, Command::Tabs) {
            match Browser::launch(&self.path) {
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
        browser.pipe.deadline = deadline;
        let result = browser.execute(command);
        #[cfg(test)]
        if browser.drop_mutation_reply && result == Err(Error::Indeterminate) {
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

    pub fn close(mut self) -> Result<()> {
        if let Some(browser) = self.browser.take() {
            browser.close()?;
        }
        Ok(())
    }
}

impl Browser {
    fn execute(&mut self, command: Command) -> Result<Value> {
        match &command {
            Command::Tabs => (),
            Command::Frames { tab }
            | Command::Snapshot { tab, .. }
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
                if !self.discovered || frame != self.documents[0].token {
                    return Err(Error::Refused);
                }
                return self.click(0, &snapshot, &element);
            }
            Command::Snapshot { frame, .. } => {
                if !self.discovered || frame != self.documents[0].token {
                    return Err(Error::Refused);
                }
                self.snapshot(0)?
            }
        };
        self.verify_documents()?;
        Ok(output)
    }
}

#[cfg(test)]
#[path = "effects.rs"]
mod tests;
