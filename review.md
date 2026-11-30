# Independent RabbitMQ template review

Date: 2026-11-30
Reviewer role: `nuclei-reviewer` (independent from the author)
Verdict: **PASS for the stated forbidden-grant forwarding detector**, with the limitations below.

## Reviewed artifact

- Template: `template.yaml`, SHA-256 `7ec6c3364a4c8e49a36531459fdc92ade3234073c03471ada91fafdb32986224`.
- Contribution copy: `http/vulnerabilities/other/rabbitmq-oauth2-token-proxy-bypass.yaml` in `/Users/alex/public_html/nuclei-rabbitmq-oauth2-token-proxy`; its hash matched the package file at review time.
- Primary source: [RabbitMQ GHSA-cfvg-5q96-8mhm](https://github.com/rabbitmq/rabbitmq-server/security/advisories/GHSA-cfvg-5q96-8mhm) and [fix PR #17937](https://github.com/rabbitmq/rabbitmq-server/pull/17937). The patch adds `check_grant_type` before provider relay and returns a local HTTP 400 `unsupported_grant_type` for `client_credentials`.
- Upstream comparison: current Nuclei contribution guide and PR template in the `nuclei-templates` worktree; no existing PR for the same RabbitMQ token-proxy issue was found by repository search.

## Evidence inspected

- `evidence/d71670efdbc5/summary.json`: template hash matched; schema validation and four scanner cases exited successfully; Docker Compose cleanup and temporary certificate removal passed.
- Actual RabbitMQ 4.4.0 with OAuth2 proxy enabled: one Nuclei finding for a provider HTTP 401 compact `invalid_client` response. A second 4.4.0 service using a provider HTTP 400 spaced JSON `invalid_client` response also produced one finding.
- Actual RabbitMQ 4.4.1 with the same OAuth2 configuration: no finding; debug trace showed the POST reached RabbitMQ and received local HTTP 400 `unsupported_grant_type`.
- Actual RabbitMQ 4.4.0 without OAuth2: no finding; debug trace showed bootstrap `oauth_enabled:false` and no token-endpoint POST.
- Application logs showed exactly two `/token` and two `/token-spaced` calls, corresponding to the normal and debug scans of the two affected services. Every call carried a `probe-` client ID and `probe-` client secret. The test provider never issues tokens.
- Debug traces reported one loaded template under the scanner's normal trust settings. The image reported Nuclei v3.11.1.

## Assessment and limits

The first request reads RabbitMQ's public OAuth bootstrap to obtain a proxy-enabled resource-server ID. The second sends a `client_credentials` request with both ID and secret deliberately invalid. The positive matcher now accepts HTTP 400 or 401 and JSON whitespace around `invalid_client`; it excludes the patched local `unsupported_grant_type` response. This is issue-specific evidence of forwarding a grant that the management UI should not relay, without requesting a usable token or changing RabbitMQ configuration.

The mock identity provider proves the RabbitMQ request path and the chosen error oracle. It does **not** prove privileged token minting, management takeover, or response compatibility with every identity provider. A deployment whose provider returns another error code or status may produce a false negative. The test covered the 4.4.0/4.4.1 pair, not each affected and fixed 4.2.x/4.3.x version. The check requires an exposed management interface with OAuth2 token proxy enabled; a negative result alone does not prove the broker is fixed. These limits should be explicit in `verification.md` and the proposed PR body.

No source edit or external publication was performed by this reviewer.
