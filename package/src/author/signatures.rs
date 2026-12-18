//! Detached Ed25519 signatures. The caller supplies only public material.
use super::{Plan, ROLES, Result, canonical, hash, input};
use crate::candidate::{key_id, public};
use ed25519_dalek::{Signature, VerifyingKey};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

pub(super) type Signatures = BTreeMap<String, Signature>;

pub(super) fn read(dir: &Path, read_file: input::Reader) -> Result<BTreeMap<String, Signatures>> {
    let mut all = BTreeMap::new();
    // At most two sets of eight root signers plus eight for each other role.
    for name in input::names(dir, 40)? {
        let (role, id) = name
            .strip_suffix(".sig")
            .and_then(|s| s.split_once('.'))
            .ok_or("invalid signature filename")?;
        input::hex32(id)?;
        if !ROLES.contains(&role) {
            return Err("unknown signature role".into());
        }
        let bytes = read_file(&dir.join(&name), 64)?;
        let signature =
            Signature::from_slice(&bytes).map_err(|_| "expected raw Ed25519 signature")?;
        all.entry(role.to_owned())
            .or_insert_with(BTreeMap::new)
            .insert(id.to_owned(), signature);
    }
    Ok(all)
}

struct Authority {
    keys: BTreeMap<String, VerifyingKey>,
    threshold: usize,
}

impl Authority {
    fn description(&self) -> Value {
        json!({"keyids":self.keys.keys().collect::<Vec<_>>(),"threshold":self.threshold})
    }
    fn quorum(&self, signatures: &Signatures) -> bool {
        self.keys
            .keys()
            .filter(|id| signatures.contains_key(*id))
            .count()
            >= self.threshold
    }
}

pub(super) struct Policy {
    authorities: BTreeMap<String, Authority>,
    expires: String,
}

impl Policy {
    pub(super) fn new(plan: &Plan) -> Result<Self> {
        let mut authorities = BTreeMap::new();
        let mut seen = BTreeSet::new();
        if plan.roles.len() != ROLES.len() {
            return Err("expected four roles".into());
        }
        for name in ROLES {
            let role = plan.roles.get(name).ok_or("missing role")?;
            if role.keys.len() > 8 || !(1..=role.keys.len()).contains(&role.threshold) {
                return Err("invalid threshold or key count".into());
            }
            let mut keys = BTreeMap::new();
            for text in &role.keys {
                let bytes = input::hex32(text)?;
                let key = VerifyingKey::from_bytes(&bytes).map_err(|_| "invalid public key")?;
                let point = key.to_edwards();
                let id = key_id(&key);
                if key.is_weak()
                    || point.compress().to_bytes() != bytes
                    || !point.is_torsion_free()
                    || !seen.insert(id.clone())
                {
                    return Err("unsupported or duplicate public key".into());
                }
                keys.insert(id, key);
            }
            authorities.insert(
                name.to_owned(),
                Authority {
                    keys,
                    threshold: role.threshold,
                },
            );
        }
        Ok(Self {
            authorities,
            expires: plan.roles["root"].expires.clone(),
        })
    }

    pub(super) fn root(&self, version: u64) -> Value {
        let mut body = json!({
            "_type":"root", "spec_version":"1.0.36", "version":version,
            "expires":self.expires, "consistent_snapshot":true, "keys":{}, "roles":{}
        });
        for (role, auth) in &self.authorities {
            body["roles"][role] = auth.description();
            for (id, key) in &auth.keys {
                body["keys"][id] = public(key);
            }
        }
        body
    }

    pub(super) fn complete(
        &self,
        name: &str,
        body: &Value,
        signatures: &Signatures,
        old: Option<&Self>,
    ) -> Result<Outcome> {
        let current = &self.authorities[name];
        let prior = old.map(|p| &p.authorities["root"]);
        let bytes = canonical(body);
        let mut entries = Vec::new();
        for (id, signature) in signatures {
            let key = current
                .keys
                .get(id)
                .or_else(|| prior?.keys.get(id))
                .ok_or("unauthorized signer")?;
            key.verify_strict(&bytes, signature)
                .map_err(|_| "invalid detached signature")?;
            entries.push(json!({"keyid":id,"sig":hex::encode(signature.to_bytes())}));
        }
        if !current.quorum(signatures) || prior.is_some_and(|v| !v.quorum(signatures)) {
            let summary = json!({
                "role":name, "version":body["version"], "expires":body["expires"],
                "sha256":hash(&bytes), "current":current.description(),
                "previous":prior.map(Authority::description),
                "verified":signatures.keys().collect::<Vec<_>>()
            });
            return Ok(Outcome::Request { bytes, summary });
        }
        let envelope = canonical(&json!({"signed":body,"signatures":entries}));
        if envelope.len() > input::MIB {
            return Err("role metadata too large".into());
        }
        Ok(Outcome::Envelope(envelope))
    }
}

pub(super) enum Outcome {
    Request { bytes: Vec<u8>, summary: Value },
    Envelope(Vec<u8>),
}
