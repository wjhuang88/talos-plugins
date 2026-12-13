# Bundle distribution options

Research for [Talos #1189](https://github.com/wjhuang88/talos/issues/1189). The publisher builds each archive once. The signed release index binds the Bundle ID, version and target to the length and SHA-256 of the complete `.tbnd` file. All mirrors must serve identical bytes. Platform selection, publisher verification and process activation belong to Talos.

| Channel | Fit for plugin releases | Operational considerations |
|---|---|---|
| HTTPS object storage (Cloudflare R2 with a custom domain, or Amazon S3 with CDN) | Publish immutable versioned paths for the `.tbnd` files and signed index. A host can stream bytes with an ordinary HTTPS client. Third parties can use the same contract on their own domain. | Configure write permissions, cache lifetime, retention and overwrite protection. S3 Object Lock protects specific object versions. A later version can still become current at the same key, so verify the signed digest. R2 reserves its managed development endpoint for non-production use. [R2](https://developers.cloudflare.com/r2/buckets/public-buckets/) · [S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) |
| OCI registry (GHCR or self-hosted Harbor) | ORAS supports pushing an arbitrary file as an artifact. Store the `.tbnd` file as one blob, pin the OCI manifest by digest, and keep the TBND digest in the Talos index. OCI referrers can link supporting attestations where supported. | A native installer must handle registry authentication challenges, manifests and blobs. GHCR documents anonymous pulls of public container images. Validate public custom artifact pulls, referrers and retention against the actual registry. Harbor adds registry operations and storage ownership. [ORAS](https://oras.land/docs/how_to_guides/pushing_and_pulling/) · [GHCR](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry) · [Harbor](https://goharbor.io/docs/2.14.0/working-with-projects/working-with-oci/) |
| GitLab Generic Package Registry | Publish arbitrary files through a package-name/version/filename API. GitLab provides SHA-256 metadata and works with project CI credentials. | Useful for a GitLab-hosted producer. Check anonymous access on the actual project, duplicate package policy and retention. Registry checksums supplement the signed Talos index. [GitLab](https://docs.gitlab.com/user/packages/generic_packages/) |

Suggested first implementation: use HTTPS for installation and keep GitHub Releases as a release page or mirror. Qualify one independent object-storage endpoint before designating it official. Add OCI consumption when a private registry or disconnected deployment needs it. No provider has been selected or provisioned.

Before selection, upload a candidate to a test namespace, download without CI credentials on a clean host, compare identical bytes across mirrors, and test unavailable origins, truncated downloads and rollback to a retained version. Measure transfer volume and geographic performance for expected users, and compare current storage, request, egress and operating costs. This comparison is documentation research; registry interoperability, availability and cost remain unverified.

## Mainland China access

Mainland China is a required user region for official Bundle distribution. Provide an HTTPS route for the entire installation chain, including the release index, signature and verification material, target archive and previous release used for rollback. Avoid a bootstrap or redirect chain that requires GitHub access. Publish the same signed release index and immutable archive bytes used worldwide. Verify every mirror against the same publisher trust and digest. Upload and verify all referenced objects before exposing an updated index.

Evaluate a mainland object store and CDN (for example Tencent COS with Tencent CDN, or Alibaba Cloud OSS with CDN) alongside the global origin. Record who operates the domain, applicable provider onboarding conditions, retention, traffic charges and recovery procedure. Tencent documents that its mainland and global acceleration regions require a filed domain. Its outside-mainland service includes Hong Kong and has different onboarding conditions. A Hong Kong endpoint is a separate candidate whose usability from mainland networks requires measurement. [Tencent CDN setup](https://cloud.tencent.com/document/product/228/41215)

[Alibaba Cloud CDN](https://help.aliyun.com/zh/cdn/getting-started/add-a-domain-name) also requires domain filing when mainland China is included. Its outside-mainland option can route mainland requests to Japan, Singapore or Hong Kong. Check the actual region and origin configuration before qualification. Confirm that the provider permits distribution of the packaged executables and that the operator controls HTTPS certificates, origin access, cache invalidation and retention.

Use a replicated regional origin so a cache miss can succeed during a global outage. Serve immutable objects at versioned paths. Keep the mutable discovery entry short-lived and publish it only after verifying each regional object. Treat stale or inconsistent metadata as a failed rollout. Preserve the last eligible signed release and report the discrepancy. The host owns trust decisions.

For qualification, start with a clean user root on actual China Telecom, China Unicom and China Mobile connections. Block GitHub and the global origin, including redirects and CDN origin fetches. Test cold and warm caches. Exercise discovery, signature and revocation retrieval, automatic target selection, download, upgrade, interrupted transfer, rejection of altered bytes and explicit rollback. Compare the verified TBND digest to the independently recorded global release. Retain failures as well as successes.

Record one row per attempt. Keep raw credentials, personal addresses and signed URL parameters out of the record.

| Time (UTC) | Province and carrier | Target and version | Scenario and cache state | Endpoint and redirect hosts | Bytes and SHA-256 | First byte / total (ms) | Outcome and evidence |
|---|---|---|---|---|---|---|---|

Endpoint procurement and mainland measurements are pending. Provider documentation and external CI cannot establish regional availability.
