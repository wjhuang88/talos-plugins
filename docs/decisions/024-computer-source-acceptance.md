# 024 Computer source acceptance and release verification

Status: Effective on reviewed merge under [#10 and claim #157](../tasks/computer-extraction.md#additional-native-targets).

## Functional evidence

A device run qualifies the behavior of the reviewed source on the recorded
platform. Keep the exact revision, host, permissions, app and binary digests,
observations and limits of that run. If testing preceded the PR, document
how the tester linked the local build to the reviewed change.

Before carrying evidence forward, compare the relevant sources, features,
locked dependencies, host behavior and packaging inputs. Review differences
that could affect behavior and repeat the affected tests when needed. A new
archive digest, a documentation change or a new CI run alone does not require
another desktop session. Investigate unexplained build differences and
disclose unresolved limits. A claim that a particular executable ran on a
device still requires evidence for those bytes.

For Windows and macOS this clarifies [decision 021](021-computer-desktop-sessions.md).
Keep each observation tied to the application and runtime that produced it.
A fixture change does not add code to the shipped helper. Keep host changes
with Talos. [Intel Mac secondary support](022-computer-intel-mac.md) retains
its explicit limits.

## Distribution

Select a fixed producer commit and a matching native build. Verify the actual
package, helper, notices, target, CLI and Kit results, withdrawal and restoration.
Preserve the build record and the separate device record. For a developer
preview, obtain the maintainer's distribution decision with any limitations.
Publish the selected file intact. Check the immutable tag, attestation and
public downloads against that file. Retain the original producer SHA when
merging documentation or the publishing workflow.

The [Windows preview record](../releases/computer-0.1.0-windows.md) applies
this decision. Existing approvals, host authorization, stable distribution
review and the ban on executing downloaded CI helpers remain in force.
