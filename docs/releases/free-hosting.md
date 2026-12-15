# Free hosting for independent publishers

Service terms checked on 2026-12-13 for [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). No account, project, billing agreement, production root, endpoint or release was created. Free allowances are subject to the provider's current terms. Neither published quotas nor a successful CI job establish mainland availability.

## Starting point

Start with a static directory on a free Pages subdomain and GitLab Generic Packages for anonymous HTTPS downloads. Keep the directory source and build instructions in version control. No dedicated server, database or custom domain is needed for this trial. Give each publisher control of their own artifact storage and keys.

Test a complete independent copy on Tencent CNB for mainland users. Include the directory, current metadata, root history and eligible rollback targets. Check for a stable public HTTPS base that serves the [signed repository layout](#portable-layout-and-checks). A Release API that returns temporary redirects cannot serve as that base. OCI requires a separate client or a future host transport. Retain the offline directory workflow.

### Direct downloads from Talos

A source build with [Talos #1302](https://github.com/wjhuang88/talos/pull/1302) supports [explicit HTTPS retrieval](https://github.com/wjhuang88/talos/blob/1bc2de4309d5f2ab6fa6b70bade4847ed37c637f/docs/reference/LANGUAGE-DOWNLOAD.md) of one Rust or Python package. The operator supplies the version, repository base and independently authenticated initial root fingerprint. Review the signed offer before approving the download. Installation leaves the package inactive. Published v0.11.7 predates this command. Automatic first-run installation and official production roots remain open.

Use an anonymous HTTPS directory on port 443. The [client](https://github.com/wjhuang88/talos/blob/1bc2de4309d5f2ab6fa6b70bade4847ed37c637f/crates/talos-cli/src/bundle/transport.rs) requests identity encoding and rejects redirects, Content-Encoding and Content-Range. Serve complete 200 responses for required files and an ordinary 404 for the absent next numbered root. A static site that returns its index page with 200 for every missing file fails this check. Keep the [base path](https://github.com/wjhuang88/talos/blob/1bc2de4309d5f2ab6fa6b70bade4847ed37c637f/crates/talos-plugin/src/signed/download.rs) free of query strings and percent escapes. For GitLab use a numeric project ID. Switching mirrors requires a fresh preview with the same trust binding.

A directory entry can identify an author, Bundle ID, compatible host versions, available targets, mirror addresses and a link to independent fingerprint verification. Treat directory data as untrusted hints. The operator must independently confirm the initial root and requested ID. A directory listing, repository name, tag, platform checksum or TLS connection cannot confer official status. Never send private keys to a directory operator. The official namespace and publisher recovery policy require host review.

## Documented service limits

| Service | Free use and constraints | Fit |
|---|---|---|
| [GitLab Generic Packages](https://docs.gitlab.com/user/packages/generic_packages/) | Free tier with a [5 GB file limit](https://docs.gitlab.com/user/gitlab_com/#package-registry-limits). [Public projects](https://docs.gitlab.com/user/packages/package_registry/) allow anonymous pulls when the registry is public. Relative filenames can preserve subdirectories. The [10 GiB repository and LFS limit](https://docs.gitlab.com/user/storage_usage_quotas/) excludes the package registry. That exclusion does not promise unlimited package retention or bandwidth. | Use a dedicated public project and publish each complete repository revision under a new package version. Disable duplicate filenames and verify anonymous redirects and exact bytes. |
| [CNB community](https://docs.cnb.cool/zh/pricing.html) | A top-level organization gets 100 GiB of object storage shared by artifacts, LFS, images and attachments. The free cloud build allowance is 160 CPU core-hours per month. Stay within the free pool without linking a paid budget. The [artifact permissions](https://docs.cnb.cool/zh/artifact/intro.html) allow anonymous pulls of public artifacts. | [ORAS can publish files](https://docs.cnb.cool/zh/artifact/oci.html) to the OCI registry. Use an accepted [custom artifact type](https://docs.cnb.cool/zh/artifact/supported-manifest-types.html). Check traffic policies and cold downloads before claiming service quality. |
| [GitLab Pages](https://docs.gitlab.com/user/project/pages/) | Static publishing with a default domain at no extra charge. [GitLab.com limits](https://docs.gitlab.com/user/gitlab_com/) apply to site size, deployments and requests. | Publish a small directory and version pointers. Keep historical artifacts in package storage. Protect the source and the job that updates pointers. |
| [Cloudflare Pages](https://developers.cloudflare.com/pages/platform/limits/) | 500 builds per month, 20,000 files on Free and 25 MiB per file. [Static requests](https://developers.cloudflare.com/pages/functions/pricing/) are free and unlimited when no Function runs. | Use static directory files. The 25 MiB cap does not cover the 128 MiB TBND file envelope. |
| [Gitee Releases](https://help.gitee.com/repository/release/create) | The [standard personal quota](https://help.gitee.com/account/usage-quota) allows 100 MB per attachment and 1 GB total per repository, shared with other attachments. Special project limits differ. | Fits the language candidate. The standard limit excludes a maximum-size TBND. Verify anonymous access before relying on a public link. |
| [SourceForge](https://sourceforge.net/create/) | Free mirrors and unlimited bandwidth for open-source projects. The [file release service](https://sourceforge.net/p/forge/documentation/Release%20Files%20for%20Download/) has a 10 GB file limit and recommends a single file per release. | Consider as an additional open-source payload mirror. Check redirects and access to every metadata file before using it as a complete repository. |
| [Cloudflare R2 Standard](https://developers.cloudflare.com/r2/pricing/) | 10 GB-month, 1 million class A operations and 10 million class B operations free monthly. Internet egress is free. Excess storage or operations cost money. [Subscription checkout](https://developers.cloudflare.com/r2/get-started/) is required and [r2.dev](https://developers.cloudflare.com/r2/buckets/public-buckets/) is for development. | Optional global object store with a controlled domain. Exclude when a strict zero bill is mandatory. [Cloudflare China Network](https://developers.cloudflare.com/china-network/) requires a separate Enterprise subscription. |
| [GitHub Packages](https://docs.github.com/en/billing/concepts/product-billing/github-packages) | Public packages are free. The [container registry](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) documents anonymous access to public container images. | Optional continuity for GitHub authors. Verify custom OCI support and anonymous pulls before adoption. Neither GHCR nor GitHub Releases can be the only route for mainland users. |

[Cloudsmith Raw](https://docs.cloudsmith.com/formats/raw-repository) excludes Raw from the Core free plan. [Alibaba Cloud DevOps](https://help.aliyun.com/zh/yunxiao/user-guide/artifact-management-1) documents generic file uploads and downloads. Anonymous public access and a sustainable free allowance for this use remain unverified. Do not count trials or startup credits as recurring free hosting.

## Mainland options and billing

CNB's [service terms](https://docs.cnb.cool/zh/saas/terms.html) cover real-name verification to create a top-level organization (3.1.1), possible reclamation of **all organization resources** after 15 days over quota without linked paid resources (3.1.3), and automatic monthly charges for linked paid usage (3.2.2). Object storage overage costs CNY 1 per GiB per month, based on daily average storage. Keep an independent copy, check total organization usage before each upload and leave room for the next release and rollback. A per-repository OCI push cap cannot limit shared attachment usage. The listed storage allowance does not establish a download traffic guarantee.

* The [CNB attachment plugin](https://cnb.cool/cnb/plugins/cnbcool/attachments) supports uploads up to 64 GB and documents `ttl: 0` for indefinite retention. It downloads by filename. Reconstruct the two expected subdirectories explicitly and check for collisions. The [Release API](https://api.cnb.cool/swagger.json) describes a 302 to a temporary URL and declares bearer authentication. Never publish that temporary URL as a permanent pointer. Anonymous Release download needs its own test.
* Public OCI pulls have a documented anonymous path. Use the OCI repository type, retain the original files as separate blobs and check the manifest and file digests. Do not assume the Docker endpoint accepts generic artifacts.
* [EdgeOne Makers](https://pages.edgeone.ai/document/billing-plan-comparison) allows 25 MB per static file on Free. Its [default project and deployment domains](https://pages.edgeone.ai/document/domain-overview) require a three-hour preview link for mainland access. That rules out a stable mainland directory on the default address. Mainland acceleration with a [custom domain](https://pages.edgeone.ai/document/custom-domain) requires ICP registration.
* [TUNA mirror requests](https://github.com/tuna/issues/issues/741) require review and a suitable synchronization method. Revisit after establishing public distribution and demand. A request cannot guarantee onboarding.

## Public HTTPS check

The [CNB plugin README pinned by commit](https://cnb.cool/cnb/plugins/cnbcool/attachments/-/git/raw/326a9dbcaf8ac30c04d1ff2daf93f0c30eb9aa78/README.md) returned HTTP 200 anonymously with no redirects. Its 13,630 bytes matched the branch copy (SHA-256 `a79df113a0483b30297908e9efcb8c31b18e039f6617cf968b1a72fc4c913fe2`). On the same date, the public project's [Release list API](https://api.cnb.cool/cnb/plugins/cnbcool/attachments/-/releases?page=1&page_size=3) returned HTTP 401 without credentials. This checks static text and a list query only. Test a known attachment and the OCI path separately. Keep an independent directory copy so an installer never needs the Release list API.

On 2026-12-13, a client without GitLab credentials fetched the [GitLab CLI 1.138.0 checksums](https://gitlab.com/api/v4/projects/34675721/packages/generic/glab/1.138.0/checksums.txt) by project number and by the project path linked from the [release](https://gitlab.com/gitlab-org/cli/-/releases/v1.138.0). Both returned HTTP 200 with zero redirects and the same 3,391 bytes. The [source archive](https://gitlab.com/api/v4/projects/34675721/packages/generic/glab/1.138.0/glab_1.138.0_source.tar.gz) also returned HTTP 200 with zero redirects. Its 37,525,207 bytes matched the listed SHA-256, `9d94035b8f2e40c7a43bedc31db30ca35f3e7b46d59e19969c82ffc0716b8fda`. This checks public transport on one connection. It establishes neither Talos publisher trust nor mainland reachability. No Talos file was uploaded.

On 2026-12-13 at 17:42 UTC, anonymous HTTP/1.1 requests over TLS with `Accept-Encoding: identity` returned 200 for the GitLab checksums by numeric project ID and the pinned CNB README. Neither response carried a redirect, Content-Encoding or Content-Range. The checksums file measured 3,391 bytes with SHA-256 `65dcee643adc3b583a57915204f75e890cfe5147fa15a82344d05933d2a7fdb9`. The CNB file matched its earlier digest. These samples covered existing files only.

### Missing root response

On 2026-12-15 around 08:30 UTC, both public directories served the existing file with its recorded SHA-256 and returned a complete 404 for `metadata/2.root.json` relative to the same directory. None of the four responses redirected or included Content-Encoding or Content-Range.

| Public directory | Existing file | Missing path |
|---|---|---|
| GitLab Generic Packages, project 34675721, glab 1.138.0 | 200, 3,391 bytes | 404, 27 bytes |
| CNB raw files, commit `326a9dbc` | 200, 13,630 bytes | 404, 39 bytes |

Set `FILE` to the numeric GitLab checksums URL or the pinned CNB README URL above. This Bash example measures both responses without following redirects. To compare SHA-256, save the first response in a fresh private directory. Count the 404 body toward the metadata budget.

```bash
for url in "$FILE" "${FILE%/*}/metadata/2.root.json"
do
  curl --disable --silent --show-error --http1.1 --noproxy '*' --proto '=https' \
    --no-location --connect-timeout 5 --max-time 12 --max-filesize 1048576 \
    --header 'Accept-Encoding: identity' --user-agent '' --output /dev/null \
    --write-out '%{http_code} bytes=%{size_download} encoding=%header{content-encoding} range=%header{content-range}\n' "$url"
done
```

The check used curl 8.24.0 on one Linux client. Before selecting a service, verify direct access to real nested metadata and signed TBND files, then repeat installation and recovery across the three mainland carriers. CNB Release attachments require separate testing.

## Per-language request and transfer estimates

The [producer run](https://github.com/wjhuang88/talos-plugins/actions/runs/49123847880) used one root per language. In the [host loopback test](https://github.com/wjhuang88/talos-plugins/issues/4#issuecomment-7677025657), the [test server](https://github.com/wjhuang88/talos/blob/88decc6aa9bd0706721d22c2312616f21d1b1610/crates/talos-cli/src/bundle/transport/tests/server.rs#L38) returned an empty 404 for the next root. Each inspection fetched four metadata files and probed the next root. Preview plus two checks during approval took 15 requests. A cold install added one TBND request. A repeat of the same eligible version used metadata only. Cold response bytes equal three times the metadata bytes plus one TBND.

| Language | Metadata bytes per inspection | TBND bytes | Cold response bytes | Repeat response bytes | 100,000 cold installs |
|---|---:|---:|---:|---:|---:|
| Rust | 3,341 | 535,922 | 545,945 | 10,023 | 54.59 GB |
| Python | 3,349 | 430,942 | 440,989 | 10,047 | 44.10 GB |

Budget 1.6 million requests for 100,000 cold installs of either language alone, including 300,000 missing-root probes. Installing both takes 32 requests and 986,934 response bytes in this example. These decimal totals exclude HTTP headers, TLS, retries and discovery. If the [observed 404 sizes](#missing-root-response) stay constant, add 81 bytes per language on GitLab or 117 on CNB for these three probes. Measure provider billing separately, including operations on missing objects and extra roots after a rotation. Keep the [mainland qualification](distribution-options.md#mainland-china-access) open until all three carriers have real receipts.

### Historical combined candidate

In [run 49064212140](https://github.com/wjhuang88/talos-plugins/actions/runs/49064212140) the four signed metadata files totalled 3,325 bytes. A target measured 647,008 bytes. One cold install fetching only the four roles and the selected target would take five file reads and 650,333 bytes. At 10,000 cold installs this is 50,000 reads and 6.50 GB. At 100,000 it is 500,000 reads and 65.03 GB. A complete copy with the test upgrade consumes 1,297,341 bytes. These estimates exclude headers, redirects, retries, checks for new roots, discovery traffic, OCI manifests and cache behavior. A native helper needs its own measurement.

At the same file size, daily retention of a full two-version copy for one year would take about 474 MB before deduplication. Budget for all publishers, platforms and retained versions separately. A storage allowance alone does not guarantee free downloads.

## Portable layout and checks

Use the [host wire decision](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/118-tbnd.md) and [signed metadata rules](https://github.com/wjhuang88/talos/blob/53fd55efb0869d3a448ab67bf214f5ce57e733fe/docs/decisions/117-signed-offline-bundle-installation.md). Keep one Bundle ID per signed repository. A registry revision must advance even when only the timestamp changes. The Bundle version can stay unchanged in a metadata-only refresh.

```text
metadata/1.root.json
metadata/1.targets.json
metadata/1.snapshot.json
metadata/timestamp.json
targets/<sha256>.<id>-<version>-<target>.tbnd
```

Retain later numbered roots, current versioned metadata and eligible rollback targets. For a GitLab public project, map each path above to `https://gitlab.com/api/v4/projects/<project-id>/packages/generic/<id>/<revision>/<path>`. Upload the immutable files first and verify every mirror. Publish timestamp last, then announce the complete revision. Never trust a mutable latest pointer to select the root or authorize a downgrade.

For CNB use an OCI manifest with individual file blobs, preserving the signed TBND bytes, metadata and checked relative paths. Pin the manifest by digest. Record the independent TBND digest separately. Confirm the exact layout survives anonymous retrieval. Do not wrap the plugin in a new distribution format. The directory must be available through a regional path before it can participate in mainland qualification.

## Before selecting a service

1. Check permitted use, service terms for executable content, upload and download limits, traffic, deletion and retention, identity requirements, billable overage and quota enforcement with no paid budget. Refuse any automatic paid upgrade. Review rules again before publishing.
2. Use a disposable project with no production keys. Verify an unauthenticated download of all files from a fresh client, including redirects, MIME handling, path preservation and exact byte digests. Try the largest supported file and a refresh using unchanged target bytes. Check interruption, stale metadata, altered bytes and rollback.
3. Repeat the [regional procedure](distribution-options.md#mainland-china-access) on actual China Telecom, China Unicom and China Mobile connections without GitHub or a global origin. Include independent access to the directory, current metadata, every required root and retained version. A provider's availability in China and a successful authenticated pull are insufficient evidence.
4. Record both public endpoints, immutable revisions, signed digests, actual transfer and request usage, current terms, expiration, outage behavior and operator decision. Keep the default transport unselected until host review and regional checks pass.
