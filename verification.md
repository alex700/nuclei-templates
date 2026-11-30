# RabbitMQ OAuth2 token proxy: preflight

Date: 2026-11-30

## Feasibility gate

Status: **conditional**. The affected and fixed RabbitMQ images are publicly available for native linux/arm64, Docker Compose works locally, and a disposable loopback-only lab is possible. A broad, non-intrusive Nuclei proof still needs testing.

1. **Observation.** In RabbitMQ 4.4.0, a POST to `/js/oidc-oauth/token-endpoint/<resource-id>` with `grant_type=client_credentials` is forwarded to the configured OAuth provider. In 4.4.1, the same grant type is rejected locally with HTTP 400 and `unsupported_grant_type`. A deliberately nonexistent client ID should prevent token issuance; provider-side logs must prove forwarding.
2. **Positive and control.** Official `rabbitmq:4.4.0-management` and `rabbitmq:4.4.1-management` image indexes were resolved and include linux/arm64. A local mock OAuth provider will act only as the test dependency; the vulnerable and fixed components remain actual RabbitMQ. A default-config RabbitMQ control is also planned.
3. **Execution invariants.** The flaw is an Erlang management-route and grant-type logic error, without a kernel, CPU timing, or native-memory invariant. Host: Apple arm64, Docker 29.9.3, Compose 5.7.0.
4. **Isolation and recovery.** The experiment must use a disposable Compose project, no production endpoints, no privileged containers, no Docker socket mounts, and host bindings on loopback only. No working OAuth token or administrator account will be created. Remove the project after capturing evidence.
5. **Prerequisites.** The affected route exists only when the management OAuth2 integration has a client secret and resource server configured. The public `/js/oidc-oauth/bootstrap.js` endpoint appears to expose the resource-server ID and `use_token_endpoint_proxy` setting; this must be confirmed on both builds. No commercial license or private image is required. Available host disk space at preflight was 6.9 GiB.
6. **Evidence.** Positive: a provider-side request for an intentionally invalid client ID plus a provider-origin error response, with no token. Negative: patched RabbitMQ returns its local `unsupported_grant_type` and the provider receives no request. Repeat on both product versions; add default OAuth-disabled and arbitrary-error controls. A generic HTTP 400 alone is insufficient.
7. **Mass-scan practicality.** The probe must derive the resource ID without target-specific input and never request a real privileged token. A provider-specific `invalid_client` error may not generalize; if no reliable cross-provider oracle survives, classify any template as conditional or block general upstream submission. Do not replace proof with a version string.

Image indexes: vulnerable `sha256:753099a19b577c322117f793f864b3129cbba96d40317221a69d73976e3c843c`; fixed `sha256:1c70aa901955dff9c3c86975cf77a9498a6e3448336a2e049dde888b44f9b977`. Redistributing official images is unnecessary; reviewers may pull these digests.

## Execution and validation

The final clean-start run is `evidence/d71670efdbc5/summary.json` (2026-11-30). The runner generated a fresh disposable TLS certificate, loaded the exact `template.yaml` with the pinned Nuclei 3.11.1 image under ordinary unsigned-template settings, started official RabbitMQ images, and removed both the Compose project and certificate after the run. Template SHA-256: `7ec6c3364a4c8e49a36531459fdc92ade3234073c03471ada91fafdb32986224`.

| Target | Product version/configuration | Scanner matches | HTTP observation |
| --- | --- | ---: | --- |
| vulnerable | RabbitMQ 4.4.0, OAuth2 proxy enabled | 1 | Provider-origin 401 `invalid_client`; provider log confirms forbidden grant forwarding with both deliberately invalid credentials. |
| vulnerable_spaced | RabbitMQ 4.4.0, OAuth2 proxy enabled with a second mock provider response style | 1 | Provider-origin 400 with spaced JSON `invalid_client`; provider log confirms forbidden grant forwarding with both deliberately invalid credentials. |
| patched | RabbitMQ 4.4.1, same OAuth2 configuration | 0 | RabbitMQ itself rejects with 400 `unsupported_grant_type`; provider receives no token request. |
| oauth_disabled | RabbitMQ 4.4.0, default management configuration | 0 | Public bootstrap reports `oauth_enabled:false`; scanner never sends the token POST. |

The two lab provider variants always return `invalid_client` and never issue a token. Their logs record only booleans showing that both supplied credential fields were synthetic invalid probes; they do not log credential values. Exactly four provider requests occurred, one each from the two vulnerable scans and their debug replays. The two controls caused none. See `evidence/d71670efdbc5/debug-*.stderr.log` and `application-logs.stdout.log` for raw local traces.

This is **actual-product validation of forbidden grant forwarding**, not validation of token minting or takeover. The detector requires an OAuth2 management configuration that exposes the token proxy and an identity provider that returns HTTP 400 or 401 with JSON `error: invalid_client` for bogus credentials. Other provider error formats can cause a false negative; a negative result is not proof that a deployment is fixed. The extractor handles a proxy-enabled resource server after zero or more earlier resource-server objects in the bootstrap, but unusual nested bootstrap structures have not been tested. The 4.2 and 4.3 affected/fixed branches were not run. The probe sends no valid credentials, creates no RabbitMQ user or token, and may leave normal failed-authentication entries in provider logs.

Reproduce from a clean package checkout with `python3 tests/verify.py /absolute/path/to/package`. The final branch file must remain byte-identical to the package template. Docker Compose, Python 3, OpenSSL, and enough disk space to pull the pinned images are required. No commercial license, private image, external target, or privileged container is required.
