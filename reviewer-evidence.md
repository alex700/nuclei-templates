# RabbitMQ OAuth2 token proxy: reviewer evidence

Template SHA-256: `7ec6c3364a4c8e49a36531459fdc92ade3234073c03471ada91fafdb32986224`.

The reproducible lab uses official RabbitMQ 4.4.0 and 4.4.1 management images and two controlled identity-provider responses. Every provider token request uses a nonexistent `probe-...` client ID and a nonexistent `probe-...` client secret. Both providers always reject requests and never issue tokens.

| Product target | Bootstrap | Token POST response | Provider requests | Nuclei finding |
| --- | --- | --- | ---: | ---: |
| RabbitMQ 4.4.0 | OAuth2 proxy enabled | 401 `{"error":"invalid_client"}` | 2, including debug replay | 1 |
| RabbitMQ 4.4.0, alternate provider | OAuth2 proxy enabled | 400 `{"error": "invalid_client"}` | 2, including debug replay | 1 |
| RabbitMQ 4.4.1 | OAuth2 proxy enabled | 400 `{"error":"unsupported_grant_type"}` | 0 | 0 |
| RabbitMQ 4.4.0 without OAuth2 | `oauth_enabled:false` | No token POST | 0 | 0 |

The complete local run is saved in `evidence/d71670efdbc5/`. `summary.json` reports passing assertions, four provider forwards from the two affected-version checks, no valid credentials, successful Compose cleanup, and removal of the generated lab certificate. The raw debug traces remain local; they contain only isolated Docker hostnames and random invalid probe strings. The script reproduces them from a clean checkout.

This detector proves a forbidden grant reached an OAuth provider. It does not exercise token minting, administrator access, or AMQP access. A deployment using an identity provider that responds differently to bogus credentials may be missed.
