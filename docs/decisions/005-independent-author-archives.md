# 005 Portable TBND files for independent authors

Status: Accepted for [#50](https://github.com/wjhuang88/talos-plugins/issues/50) upon independent review and merge of [#51](https://github.com/wjhuang88/talos-plugins/pull/51).

## Decision

An author needs to package their own language guest with the documents that govern its distribution. The [official packager](../../package/src/archive.rs) embeds this project's license, notices and version. Reusing those defaults for another project can give users the wrong attribution. Copying the encoder would create two implementations of the same format.

Add a separate command to the existing Rust tool. Share the checked WASM reader, deterministic encoder and compression boundary. Leave the official inputs, commands and signed candidates under [decision 004](004-language-packages.md). Preserve byte-for-byte output for unchanged official inputs.

```text
talos-plugin-package author-archive ID LANGUAGE VERSION MODULE.wasm LICENSE NOTICES NEW_FILE.tbnd
```

This command produces one **unsigned** file. It does not read credentials, start a guest, invoke a signing service or contact the network. Use [Talos ADR-118](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/docs/decisions/118-tbnd.md) and the [producer rules](003-tbnd.md). Pin the [host validation profile](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/crates/talos-plugin/src/archive.rs) for compatibility tests. Keep the Rust implementation independent of host source.

## Input and output

- Use the author's ID for the Bundle and single component. Require lowercase ASCII letters, digits, hyphens or underscores, starting with a letter or digit, at most 64 bytes. Reject Windows device names and Bundle IDs `talos-language-rust`, `talos-language-python` and `talos-languages`. This local guard confers no name ownership. Require the language field to meet the same syntax and reject known shorthands such as `rs` and `py`. Use the host's [canonical language mapping](https://github.com/wjhuang88/talos/blob/f19d5125fc15c42a24a5992dce2f10d62bb91513/crates/talos-text/src/lib.rs#L421-L440) as the reference for tests. Preserve unknown well-formed IDs such as `example`. Host validation remains authoritative. Accept three canonical decimal u32 version fields following the existing producer convention.
- Require explicit, bounded regular input files in a directory controlled by the author. Reject final symlinks, special files and empty inputs. Keep the current 16 MiB binary WASM limit and ABI 2 checks. The author supplies the exact license and notices appropriate to this build. Limit each asset to 64 MiB and the whole encoded file to 128 MiB. Preserve bytes. Never infer a license, follow manifest paths or include unrelated files from the working directory.
- Emit TBND v1, schema 3, host protocol 1, `language.<language>` version 1.0.0, portable WASM ABI 2, `plugins/<id>/provider.wasm`, `assets/license` and `assets/third-party-notices.txt`. Keep the single frame, sorted entry order, size limits and independent decoding of [decision 003](003-tbnd.md). Use a new destination, preserve existing entries, report incomplete writes as failures and print the final length and SHA-256 only on success.
- Run the Kit on the finished file before signing. Structural checks cannot establish correct language behavior or legal sufficiency. Test the author's actual behavior separately. Publication, signatures and trust need the [next decision](../proposals/independent-publishers.md). Talos retains admission, lifecycle, name conflicts and permission policy.

## Recovery

On a regression, stop distributing affected outputs and withdraw the new command. Keep the official workflow and existing installations unchanged. Preserve failing files for diagnosis. Rebuild from reviewed inputs and verify the result before offering a new version. See [archive acceptance](../tasks/independent-authors.md#archive-acceptance).
