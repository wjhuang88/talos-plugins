use super::*;

fn sample() -> [Artifact; 2] {
    [
        Artifact::new("1.0.0", vec![1]),
        Artifact::new("1.0.1", vec![2]),
    ]
}

fn expiry() -> Result<Timestamp> {
    Ok(Timestamp::from_second(Timestamp::now().as_second() + 300)?)
}

#[test]
fn public_key_vector() -> Result<()> {
    let bytes = hex::decode("d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")?;
    let key = VerifyingKey::from_bytes(bytes.as_slice().try_into()?)?;
    assert_eq!(
        key_id(&key),
        "74c181c7ad8a0855d4b55e44d2ba87aabdddb196832571f15f92fece332e4916"
    );
    Ok(())
}

#[test]
fn fresh_disjoint_keys_and_strict_roles() -> Result<()> {
    let expires = expiry()?;
    let a = roles(&sample(), expires)?;
    let b = roles(&sample(), expires)?;
    let unique: BTreeSet<_> = a.iter().chain(&b).map(|r| key_id(&r.verifier)).collect();
    assert_eq!(unique.len(), 8);
    for (mut role, wrong) in a.into_iter().zip(b) {
        role.verify(Timestamp::now())?;
        assert!(role.verify(expires).is_err());
        let saved = role.envelope.clone();
        let mut parsed: Value = serde_json::from_slice(&saved)?;
        parsed["signatures"][0]["sig"] = json!("00".repeat(64));
        role.envelope = canonical(&parsed);
        assert!(role.verify(Timestamp::now()).is_err());
        role.envelope = saved;
        role.envelope.push(b'\n');
        assert!(role.verify(Timestamp::now()).is_err());
        role.envelope.pop();
        role.verifier = wrong.verifier;
        assert!(role.verify(Timestamp::now()).is_err());
    }
    Ok(())
}

#[test]
fn both_eligible_releases_and_no_extra_exports() -> Result<()> {
    let mut files = sample();
    let mut chain = roles(&files, expiry()?)?;
    let stage = tempfile::tempdir()?;
    export(stage.path(), &files, &chain)?;
    let changed = stage.path().join("targets").join(files[0].filename());
    fs::write(&changed, [3])?;
    assert!(identical(&changed, &files[0].bytes).is_err());
    let stage = tempfile::tempdir()?;
    fs::write(stage.path().join("extra"), [])?;
    assert!(export(stage.path(), &files, &chain).is_err());
    files[0].bytes[0] ^= 1;
    assert!(export(tempfile::tempdir()?.path(), &files, &chain).is_err());
    files[0].bytes[0] ^= 1;
    chain[1].body["targets"]
        .as_object_mut()
        .ok_or("bad test role")?
        .remove(&files[0].name);
    assert!(export(tempfile::tempdir()?.path(), &files, &chain).is_err());
    files[1].name = files[0].name.clone();
    assert!(roles(&files, expiry()?).is_err());
    Ok(())
}

#[test]
fn exact_archive_rechecked_before_export() -> Result<()> {
    let tmp = tempfile::tempdir()?;
    let root = tmp.path();
    let wasm = crate::tests::VALID;
    let rust = wat::parse_str(wasm)?;
    let python = wat::parse_str(wasm.replace("1024", "1025"))?;
    for (lang, bytes) in [("rust", &rust), ("python", &python)] {
        fs::create_dir(root.join(lang))?;
        fs::write(root.join(lang).join("provider.wasm"), bytes)?;
    }
    let original = archive::encode(&rust, &python, VERSION)?;
    let bundle = root.join("talos-languages-portable.tbnd");
    fs::write(&bundle, &original)?;
    let output = root.join("output");
    publish(root, &output)?;
    let path = output
        .join("targets")
        .join(format!("{}.{ID}-{VERSION}-portable.tbnd", hash(&original)));
    assert_eq!(fs::read(path)?, original);
    assert!(publish(root, &output).is_err());
    fs::write(&bundle, archive::encode(&python, &rust, VERSION)?)?;
    let bad = root.join("rejected");
    assert!(publish(root, &bad).is_err());
    assert!(!bad.exists());
    Ok(())
}
