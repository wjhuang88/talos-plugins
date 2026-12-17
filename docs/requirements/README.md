# Requirements

Owner: wjhuang88

The initial channel for official packages, including first setup, is [GitHub Releases](../tasks/github-releases.md). The [regional requirement](../tasks/distribution-followup.md) is deferred and does not gate the initial GitHub channel.

Register each request with its source, user-visible outcome and acceptance before assigning a delivery slice.

Official delivery is tracked in [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). First user outcome: Rust and Python requests both succeed in one installed session.

Users in mainland China must be able to install, update and roll back the same verified release when GitHub and the global origin are unavailable. Record [regional qualification](../releases/distribution-options.md#mainland-china-access) for the index, verification material, selected archives and retained versions.

Independent developers must be able to sign and distribute their own [TBND files](../tasks/tbnd.md) without Talos private keys or a mandatory central signing service. The [free hosting study](../releases/free-hosting.md) covers the initial candidates. The official language signer is a temporary fixture. [Issue #50](../tasks/independent-authors.md) covers portable packaging and [offline export with external signatures](../author-signing.md). Key custody and online delivery need separate review under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189).

The maintainer requested [one independently downloadable package per programming language](../tasks/language-extraction.md#per-language-packages). A request for Rust must not pull Python and vice versa. Exclude both from the host's first-run starter set. Qualify each under an independent root in the same private test store.

For [Computer #10](../tasks/computer-extraction.md#fixture-packaging), a maintainer needs to verify that a per-target TBND contains the tested fixture executable and its notices. Compare the same archive in Talos and the Kit without installing it or starting a process from the archive. Keep device evidence separate.
