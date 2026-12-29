# Architecture decisions

Owner: wjhuang88

[Decision 029](029-computer-actions.md) covers native window actions and compatibility under #210.

[Decision 028](028-regular-languages-and-discovery.md) covers the regular 0.3.2 releases and explicit plugin version lookup.

[Decision 027](027-direct-language-releases.md) covers the 21 regular GitHub releases under #197.

[Decision 026](026-browser-session.md) covers one local Browser candidate, the live helper exchange and its withdrawal.

[Decision 025](025-browser-pipe.md) selects private Chromium pipes for the local Browser fixture.

[Decision 024](024-computer-source-acceptance.md) distinguishes Computer source acceptance from verification of release files.

[Decision 023](023-winforms-window-identity.md) covers HWND ownership checks for WinForms providers that report a zero UIA process identifier.

[Decision 022](022-computer-intel-mac.md) defines secondary Intel Mac support and joint macOS preview delivery for Computer.

[Decision 021](021-computer-desktop-sessions.md) extends Computer sessions to Windows UIA and macOS AX candidates.

[Decision 020](020-computer-session.md) covers embedding and supervised Computer sessions under #10.

[Decision 019](019-developer-preview.md) covers local developer custody and restricted publication of reviewed language prereleases.

[Decision 018](018-restricted-publisher.md) covers offline rehearsal of a restricted release job for one reviewed language draft.

[Decision 017](017-publication-protection.md) covers repository protections and read-only checks before language publication.

[Decision 016](016-language-transfer.md) covers ordered transfer to a language draft and verification of draft and public downloads.

[Decision 015](015-language-downloads.md) covers offline comparison of a reviewed GitHub release with one language download.

[Decision 014](014-computer-recordings.md) defines offline examples from the local Computer simulator.

[Decision 013](013-language-trial.md) covers public key separation and renewal dates in the two language plans.

[Decision 012](012-computer-host-checks.md) covers checking signed simulated Computer packages with each Talos preview download.

[Decision 011](011-language-release-signatures.md) defines offline signing for one official language candidate at a time.

[Decision 010](010-computer-preview-targets.md) aligns simulated Computer packages with the Talos preview targets.

[Decision 009](009-computer-fixture-signing.md) covers a signed repository for the three simulated Computer targets under [#10](../tasks/computer-extraction.md#disposable-fixture-signing).

[Decision 008](008-github-releases.md) covers initial GitHub Releases distribution for official packages and first setup.

Record context, alternatives, compatibility, security impact, reviewer, disposition and rollback in a numbered decision before adopting a new boundary.

Host-owned contract proposals remain under [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). [Decision 001](001-project-license.md) records the project license and imported notice handling.

[Decision 002](002-ephemeral-signing.md) covers disposable language release candidates under #26.

[Decision 003](003-tbnd.md) pins the TBND producer contract for [#31](../tasks/tbnd.md).

[Decision 004](004-language-packages.md) defines separate Rust and Python TBND files under [#4](../tasks/language-extraction.md#per-language-packages).

[Decision 005](005-independent-author-archives.md) covers portable TBND packaging for [independent authors](../tasks/independent-authors.md).

[Decision 006](006-external-author-signing.md) defines external signing and verified offline export for [#50](../tasks/independent-authors.md#external-signing-assignment).

[Decision 007](007-computer-fixture-package.md) defines test-only per-target packaging for the [Computer fixture](../tasks/computer-extraction.md#fixture-packaging).
