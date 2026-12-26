//! Separate test binaries for installed-host qualification. No production
//! command, argument or environment variable selects these behaviors.
//! A failed witness stops the test process before a response can pass.
use crate::{Browser, Error, Result, fixture};
use serde_json::{Value, json};

const REPLACE: bool = cfg!(feature = "qualification-replace");
const ORIGIN: bool = cfg!(feature = "qualification-origin");
const LOST: bool = cfg!(feature = "qualification-lost");
const _: () = assert!(REPLACE as u8 + ORIGIN as u8 + LOST as u8 == 1);

#[derive(Default)]
pub(super) struct Evidence {
    replacement_world: Option<u64>,
    pub(super) lost: bool,
}

pub(super) fn page_script() -> &'static str {
    // Label the binary even when the compiled behavior has no page script.
    std::hint::black_box(if LOST {
        "talos-browser/qualification/lost"
    } else if ORIGIN {
        "talos-browser/qualification/origin"
    } else {
        "talos-browser/qualification/replace"
    });
    if LOST {
        ""
    } else if ORIGIN {
        r#"<script nonce="local-counter">
            document.addEventListener("afterSnapshot", () => {
                document.querySelectorAll("iframe")[1].src = "/same";
            }, {once:true});
        </script>"#
    } else {
        r#"<script nonce="local-counter">
            document.addEventListener("afterSnapshot", () => {
                const f = document.querySelectorAll("iframe")[1];
                f.replaceWith(f.cloneNode(true));
            }, {once:true});
        </script>"#
    }
}

const COUNTS: &str =
    "[document.getElementById('count').textContent,document.getElementById('misses').textContent]";

impl Browser {
    pub(super) fn observe_qualification(
        &mut self,
        operation: Option<&str>,
        result: &Result<Value>,
    ) {
        if operation == Some("snapshot")
            && !LOST
            && let Ok(out) = result
            && self.documents[2]
                .snapshot
                .as_ref()
                .is_some_and(|s| out["snapshotRef"] == s.token)
        {
            // The original snapshot is complete. Change the page and prove
            // the new document loaded before releasing this test snapshot.
            self.replace_child().expect("replacement load");
            self.verify_effects();
        }
        if operation == Some("click") {
            if LOST {
                assert!(self.evidence.lost);
                assert_eq!(*result, Err(Error::Indeterminate));
            } else {
                assert!(self.evidence.replacement_world.is_some());
                assert_eq!(*result, Err(Error::Context));
            }
            self.verify_effects();
        }
    }

    fn replace_child(&mut self) -> Result<()> {
        self.evaluate(
            0,
            "document.dispatchEvent(new Event('afterSnapshot'))",
            true,
        )?;
        let (url, origin) = if ORIGIN {
            (fixture::SAME, fixture::ORIGIN)
        } else {
            (fixture::CROSS, fixture::CROSS_ORIGIN)
        };
        // CDP can report the in-between about:blank frame. Every query and
        // the load barrier share the original request's deadline.
        loop {
            let tree = self.call("Page.getFrameTree", json!({}))?;
            let Some(children) = tree["frameTree"]["childFrames"].as_array() else {
                continue;
            };
            let Some(frame) = children.iter().map(|child| &child["frame"]).find(|f| {
                f["id"] != self.documents[1].id
                    && f["url"] == url
                    && f["securityOrigin"] == origin
                    && f["parentId"] == self.page
                    && f["loaderId"] != self.documents[2].loader
                    && (ORIGIN || f["id"] != self.documents[2].id)
            }) else {
                continue;
            };
            let id = frame["id"].as_str().ok_or(Error::Context)?;
            let loader = frame["loaderId"].as_str().ok_or(Error::Context)?;
            self.pipe.wait_for_load(&self.session, id, loader)?;
            let world = self.call(
                "Page.createIsolatedWorld",
                json!({
                    "frameId":id, "worldName":"qualification-observer"
                }),
            )?;
            self.evidence.replacement_world =
                Some(world["executionContextId"].as_u64().ok_or(Error::Context)?);
            return Ok(());
        }
    }

    fn verify_effects(&mut self) {
        for index in [0, 1] {
            assert_eq!(
                self.evaluate(index, COUNTS, true).unwrap()["value"],
                json!(["Counter: 0", "0"])
            );
        }
        if LOST {
            // Independent CDP read after suppressing the actual mutation reply.
            assert_eq!(
                self.evaluate(2, COUNTS, true).unwrap()["value"],
                json!(["Counter: 1", "0"])
            );
        } else {
            let observed = self
                .call(
                    "Runtime.evaluate",
                    json!({
                        "contextId":self.evidence.replacement_world.unwrap(), "expression":COUNTS,
                        "returnByValue":true
                    }),
                )
                .unwrap();
            assert_eq!(observed["result"]["value"], json!(["Counter: 0", "0"]));
        }
        let mut expected = vec![fixture::ROOT, fixture::SAME, fixture::CROSS];
        if !LOST {
            expected.push(if ORIGIN {
                fixture::SAME
            } else {
                fixture::CROSS
            });
        }
        let mut fulfilled: Vec<_> = self
            .pipe
            .traffic
            .iter()
            .filter(|(method, _)| *method == "Fetch.fulfillRequest")
            .map(|(_, url)| url.as_str())
            .collect();
        expected.sort_unstable();
        fulfilled.sort_unstable();
        assert_eq!(fulfilled, expected);
    }
}
