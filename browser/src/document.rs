//! Hold the original document and node. Names and selectors are never references.
use crate::{Browser, Error, Result, fixture};
use serde_json::{Value, json};

const BUTTON: &str = r#"(() => {
    const buttons = document.querySelectorAll('button:not([hidden])');
    return buttons.length === 1 ? buttons[0] : null;
})()"#;

pub(crate) struct Snapshot {
    pub(crate) token: String,
    pub(crate) element: String,
    pub(crate) object: String,
}

pub(crate) struct Document {
    pub(crate) id: String,
    pub(crate) loader: String,
    pub(crate) url: &'static str,
    pub(crate) origin: &'static str,
    pub(crate) token: String,
    world: u64,
    count: u8,
    pub(crate) snapshot: Option<Snapshot>,
}

fn identifier(value: &Value) -> Result<String> {
    value
        .as_str()
        .filter(|s| !s.is_empty() && s.len() <= 128)
        .map(str::to_owned)
        .ok_or(Error::Context)
}

fn verify_frame(frame: &Value, url: &str, origin: &str, parent: Option<&str>) -> Result<()> {
    if frame["url"] != url
        || frame["securityOrigin"] != origin
        || frame.get("parentId").map(Value::as_str) != parent.map(Some)
        || frame.get("urlFragment").is_some()
        || frame.get("unreachableUrl").is_some()
    {
        return Err(Error::Context);
    }
    Ok(())
}

fn tree_nodes(tree: &Value) -> Result<Vec<&Value>> {
    let root = &tree["frameTree"];
    let children = root["childFrames"].as_array().ok_or(Error::Context)?;
    if children.len() != 2 || children.iter().any(|c| c.get("childFrames").is_some()) {
        return Err(Error::Context);
    }
    // A page can finish the two children in either order. Normalize the
    // fixture layout for discovery only. Every subsequent check requires
    // the original frame ID and loader as well as the expected origin.
    let child = |url: &str| {
        children
            .iter()
            .find(|c| c["frame"]["url"] == url)
            .map(|c| &c["frame"])
            .ok_or(Error::Context)
    };
    Ok(vec![
        &root["frame"],
        child(fixture::SAME)?,
        child(fixture::CROSS)?,
    ])
}

impl Browser {
    pub(crate) fn bind_documents(&mut self) -> Result<()> {
        let tree = self.call("Page.getFrameTree", json!({}))?;
        let nodes = tree_nodes(&tree)?;
        let mut docs = Vec::new();
        for (i, (url, origin)) in [
            (fixture::ROOT, fixture::ORIGIN),
            (fixture::SAME, fixture::ORIGIN),
            (fixture::CROSS, fixture::CROSS_ORIGIN),
        ]
        .into_iter()
        .enumerate()
        {
            let node = nodes[i];
            verify_frame(node, url, origin, (i > 0).then_some(self.page.as_str()))?;
            let id = identifier(&node["id"])?;
            let loader = identifier(&node["loaderId"])?;
            if (i == 0 && (id != self.page || loader != self.document))
                || docs
                    .iter()
                    .any(|d: &Document| d.id == id || d.loader == loader)
            {
                return Err(Error::Context);
            }
            let world = self.call(
                "Page.createIsolatedWorld",
                json!({"frameId":id,"worldName":"talos-fixture"}),
            )?;
            let world = world["executionContextId"].as_u64().ok_or(Error::Context)?;
            let token = self.mint()?;
            docs.push(Document {
                id,
                loader,
                url,
                origin,
                world,
                count: 0,
                token,
                snapshot: None,
            });
        }
        self.documents = docs;
        for i in 0..self.documents.len() {
            let installed = self.evaluate(i, include_str!("current.js"), true)?;
            if installed["value"] != true {
                return Err(Error::Context);
            }
        }
        self.pipe.call(
            None,
            "Target.setDiscoverTargets",
            json!({"discover":true,"filter":[{"type":"page"}]}),
        )?;
        self.pipe.observe_changes();
        self.verify_documents()
    }

    pub(crate) fn verify_documents(&mut self) -> Result<()> {
        // A navigation can destroy the old isolated world. Check pending
        // lifecycle events before attempting to use that world.
        if self.pipe.changed {
            return Err(Error::Context);
        }
        // Detect a switch away and back as well as a currently hidden tab.
        if self.evaluate(0, "globalThis.currentFixture()", true)?["value"] != true {
            return Err(Error::Context);
        }
        let tree = self.call("Page.getFrameTree", json!({}))?;
        let nodes = tree_nodes(&tree)?;
        if self.pipe.changed || nodes.len() != self.documents.len() {
            return Err(Error::Context);
        }
        for (index, (node, doc)) in nodes.iter().zip(&self.documents).enumerate() {
            if node["id"] != doc.id || node["loaderId"] != doc.loader {
                return Err(Error::Context);
            }
            verify_frame(
                node,
                doc.url,
                doc.origin,
                (index > 0).then_some(self.page.as_str()),
            )?;
        }
        Ok(())
    }

    pub(crate) fn evaluate(
        &mut self,
        index: usize,
        expression: &'static str,
        by_value: bool,
    ) -> Result<Value> {
        let document = &self.documents[index];
        let mut reply = self.call(
            "Runtime.evaluate",
            json!({
                "expression":expression,
                "contextId":document.world,
                "returnByValue":by_value,
                "silent":true
            }),
        )?;
        if reply.get("exceptionDetails").is_some() {
            return Err(Error::Context);
        }
        Ok(reply["result"].take())
    }

    pub(crate) fn read(&mut self, index: usize) -> Result<Value> {
        // Never serialize page text. Only a bounded integer may cross from
        // the selected isolated world, and it must match the confirmed count.
        let reply = self.evaluate(index, "globalThis.fixtureCount()", true)?;
        #[cfg(test)]
        if self.expire_observation {
            self.pipe.control.deadline = std::time::Instant::now();
        }
        let count = self.documents[index].count;
        if count > 32 || reply["value"] != count {
            return Err(Error::Context);
        }
        Ok(json!({"kind":"Read","text":format!("Counter: {count}"),"truncated":false}))
    }

    pub(crate) fn snapshot(&mut self, index: usize) -> Result<Value> {
        if let Some(previous) = self.documents[index].snapshot.take() {
            self.call("Runtime.releaseObject", json!({"objectId":previous.object}))?;
        }
        let node = self.evaluate(index, BUTTON, false)?;
        if node["subtype"] != "node" || node["className"] != "HTMLButtonElement" {
            return Err(Error::Context);
        }
        let object = identifier(&node["objectId"])?;
        let accessibility = self.call(
            "Accessibility.getPartialAXTree",
            json!({"objectId":object,"fetchRelatives":false}),
        )?;
        let elements = accessibility["nodes"].as_array().ok_or(Error::Context)?;
        if elements.len() != 1
            || elements[0]["ignored"] != false
            || elements[0]["role"]["value"] != "button"
            || elements[0]["name"]["value"] != "Increment"
            || !self.check_button(index, &object, false)?
        {
            return Err(Error::Context);
        }
        let token = self.mint()?;
        let element = self.mint()?;
        let out = json!({
            "kind":"Snapshot","snapshotRef":token,
            "nodes":[{"elementRef":element,"parentElementRef":null,
                      "role":"button","name":"Increment","states":[]}],
            "truncated":false
        });
        self.documents[index].snapshot = Some(Snapshot {
            token,
            element,
            object,
        });
        Ok(out)
    }

    pub(crate) fn click(&mut self, index: usize, snapshot: &str, element: &str) -> Result<Value> {
        if self.documents[index].count >= 32 {
            return Err(Error::Limit);
        }
        let selected = &mut self.documents[index].snapshot;
        let current = selected.as_ref().ok_or(Error::StaleElement)?;
        if current.token != snapshot || current.element != element {
            return Err(Error::StaleElement);
        }
        // No caller can use this handle twice, even after a failed dispatch.
        let current = selected.take().ok_or(Error::StaleElement)?;
        self.verify_documents()?;
        let prior = self.pipe.last_send();
        let clicked = self
            .check_button(index, &current.object, true)
            .map_err(|e| {
                if self.pipe.last_send() == prior {
                    e
                } else {
                    Error::Indeterminate
                }
            })?;
        if !clicked {
            self.call("Runtime.releaseObject", json!({"objectId":current.object}))?;
            return Err(Error::StaleElement);
        }
        self.call("Runtime.releaseObject", json!({"objectId":current.object}))
            .map_err(|_| Error::Indeterminate)?;
        self.documents[index].count += 1;
        self.verify_documents().map_err(|_| Error::Indeterminate)?;
        Ok(json!({"kind":"Ack","operation":"click","status":"ok"}))
    }

    fn check_button(&mut self, index: usize, object: &str, click: bool) -> Result<bool> {
        let doc = &self.documents[index];
        let reply = self.call(
            "Runtime.callFunctionOn",
            json!({
                "objectId":object,"functionDeclaration":include_str!("button.js"),
                "arguments":[{"value":doc.url},{"value":doc.origin},{"value":click},{"value":doc.count}],
                "returnByValue":true,"silent":true
            }),
        )?;
        // Fault injection drops the actual CDP result before interpreting it.
        #[cfg(feature = "qualification-lost")]
        if click && index == 2 {
            self.evidence.lost = true;
            return Err(Error::Transport);
        }
        #[cfg(test)]
        if click && self.cancel_after_effect {
            self.pipe.control.cancelled = || true;
            self.pipe.control.budget()?;
        }
        #[cfg(test)]
        if click && self.drop_mutation_reply {
            return Err(Error::Transport);
        }
        if reply.get("exceptionDetails").is_some() {
            return Err(Error::Context);
        }
        reply["result"]["value"].as_bool().ok_or(Error::Context)
    }
}
