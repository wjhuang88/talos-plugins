use crate::{Error, Result};
use base64::{Engine, engine::general_purpose::STANDARD};
use serde_json::{Value, json};
pub(crate) const ORIGIN: &str = "http://127.0.0.1:18080";
pub(crate) const ROOT: &str = "http://127.0.0.1:18080/";
const PAGE: &str =
    "<!doctype html><meta charset=utf-8><title>Local counter</title><button>Increment</button>";
pub(crate) fn respond(p: &Value) -> Result<(&'static str, Value)> {
    let id = p["requestId"].as_str().ok_or(Error::Protocol)?;
    let req = &p["request"];
    if req["url"] == ROOT && req["method"] == "GET" && p["resourceType"] == "Document" {
        Ok((
            "Fetch.fulfillRequest",
            json!({"requestId":id,"responseCode":200,
        "responseHeaders":[{"name":"Content-Type","value":"text/html; charset=utf-8"},
        {"name":"Content-Security-Policy","value":"default-src 'none'; base-uri 'none'; form-action 'none'"}],
        "body":STANDARD.encode(PAGE)}),
        ))
    } else {
        Ok((
            "Fetch.failRequest",
            json!({"requestId":id,"errorReason":"BlockedByClient"}),
        ))
    }
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn no_fallthrough() {
        for (url, method, kind) in [
            (ROOT, "POST", "Document"),
            (ROOT, "GET", "Script"),
            ("http://127.0.0.1:18080/?x", "GET", "Document"),
            ("https://example.invalid", "GET", "Document"),
        ] {
            let (name, p) = respond(
                &json!({"requestId":"x","resourceType":kind,"request":{"url":url,"method":method}}),
            )
            .unwrap();
            assert_eq!(name, "Fetch.failRequest");
            assert!(p.get("body").is_none());
        }
    }
}
