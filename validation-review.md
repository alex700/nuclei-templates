# Independent RabbitMQ package validation

Date: 2026-11-30
Reviewer: `/root/rabbitmq_validate`, `nuclei-validator` profile
Verdict: **PASS for the stated conditional forbidden-grant forwarding detector**
Evidence level: **actual RabbitMQ product with controlled identity-provider responses**

## Artifacts and commands

- Contribution worktree commit: `78bed937c87a2fa1fe51b147aad7bc2a9f798969`.
- Reviewer package worktree commit: `b6d283591668c01e69c94f91ec41f1b6524c6c60`.
- `shasum -a 256 template.yaml ../nuclei-rabbitmq-oauth2-token-proxy/http/vulnerabilities/other/rabbitmq-oauth2-token-proxy-bypass.yaml`: both `7ec6c3364a4c8e49a36531459fdc92ade3234073c03471ada91fafdb32986224`.
- `python3 -m json.tool manifest.json` and `python3 -m json.tool tests/lab.json`: both parsed successfully. Manifest hash equals the tested file; `info.author` is `alex700`.
- From the committed reviewer package worktree, `python3 tests/verify.py "$PWD"`: exit 0, created local evidence at `/Users/alex/public_html/nuclei-rabbitmq-oauth2-evidence/evidence/7eb2a2a6f3dc/`.
- `git show --check --oneline HEAD`: no whitespace errors. Tracked package files remained unchanged after the run.

## Direct observations

The pinned Nuclei v3.11.1 scanner reported `Templates loaded for current scan: 1` under ordinary unsigned-template trust settings. The runner's schema validation and all four actual-product scans exited successfully:

| Target | HTTP trace | Provider trace | Findings |
| --- | --- | --- | ---: |
| RabbitMQ 4.4.0 | Bootstrap 200; token POST 401 `invalid_client` | Two `/token` requests (scan and debug replay) | 1 |
| RabbitMQ 4.4.0, alternate provider | Bootstrap 200; token POST 400 with spaced JSON `invalid_client` | Two `/token-spaced` requests (scan and debug replay) | 1 |
| RabbitMQ 4.4.1 | Bootstrap 200; token POST 400 `unsupported_grant_type` | None | 0 |
| RabbitMQ 4.4.0, OAuth disabled | Bootstrap 200 with `oauth_enabled:false`; no token POST | None | 0 |

All four provider log records confirm `client_credentials` with invalid `probe-` client IDs and invalid `probe-` client secrets. The test provider code always rejects token requests; it has no issuance path. The run summary reports `assertions_passed`, `invalid_credentials_confirmed`, and `cleanup_passed` as true. I independently checked the debug and provider logs. `docker ps -a --filter label=com.docker.compose.project=nuclei-lab-7eb2a2a6f3dc` returned no containers, and `lab/certs` contains no generated certificate or private key. `git ls-files` found no key or certificate in the reviewer package. The only configured secret is the obviously synthetic `lab-secret-never-publish` in the isolated lab configuration.

## Scope and limitations

The positive finding establishes that RabbitMQ forwarded a forbidden grant to the configured provider. It does not establish privileged token minting, management or AMQP takeover, or compatibility with every identity provider. A provider returning an error other than HTTP 400/401 JSON `invalid_client` can cause a false negative. Only the 4.4.0/4.4.1 product pair was run. The 4.2 and 4.3 branches and uncommon OAuth bootstrap structures were not tested. Normal failed-authentication logging may occur. These limits are disclosed in `verification.md` and `pr-description.md`.

Skipped required scenarios: none for the stated 4.4.x forwarding detector. Broader provider compatibility and every affected release are outside this validation claim.
