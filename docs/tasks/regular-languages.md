# Rust and Python releases and plugin discovery

Status: In progress

[Plugin #205](https://github.com/wjhuang88/talos-plugins/issues/205) ·
[Host #616](https://github.com/wjhuang88/talos/issues/616) ·
[Claim #206](https://github.com/wjhuang88/talos-plugins/pull/206) ·
wjhuang88 / Codex on reviewed merge

## Assignment

[I005](../iterations/I005-regular-languages.md) covers two direct releases
and a machine-readable record of current packages. Follow
[decision 028](../decisions/028-regular-languages-and-discovery.md).
The maintainer approved the exact two ordinary files in the
[0.3.2 build record](language-extraction.md#portable-032-build-inputs),
their protected tags, environment review after qualification, public
delivery and a discovery index. Preserve the 0.3.0 previews, their signed
history and all existing releases. Leave the original #4 closed, other
language delivery under #197 and host decisions under #616.

Use [b81af3db](https://github.com/wjhuang88/talos-plugins/commit/b81af3dbbcce7f91bb842a6152cbb1a33c065913)
and its [nine successful main jobs](https://github.com/wjhuang88/talos-plugins/actions/runs/52228346798).
Compare each locked build to the original Kit, module, archive, license
and notices. Obtain independent technical, API, security and notice
review, check installed-host replacement and rollback and retain the
host receipt. Publish one regular immutable release per language and
verify the public bytes and attestations. Record each URL, length, ID,
digest, source and run before retiring the temporary publisher.

## Discovery boundary

The host owner and producer agreed to a schema version and unique
(package ID, target, channel) rows with numeric release versions,
component and protocol information, exact source, tag and file pins.
Provide a public raw JSON endpoint and a commit-specific copy for review.
Test the generated file and invalid inputs offline. Verify it against
public releases after publication. Discovery is informational. The
[host contract](https://github.com/wjhuang88/talos/blob/a2033645cf417ab26c6a656a9039caa325619e59/docs/decisions/153-direct-releases.md)
retains fixed installation inputs. The host team handles installer
changes and any later client for this index.
