# Sources

- [RabbitMQ official advisory, GHSA-cfvg-5q96-8mhm](https://github.com/rabbitmq/rabbitmq-server/security/advisories/GHSA-cfvg-5q96-8mhm): affected versions, prerequisites, route, observed token-minting impact, and test configuration.
- [RabbitMQ fix PR #17937](https://github.com/rabbitmq/rabbitmq-server/pull/17937): local grant-type restriction in the token proxy. Reviewed the public diff on 2026-11-30.
- [RabbitMQ v4.4.0 token-proxy source](https://raw.githubusercontent.com/rabbitmq/rabbitmq-server/v4.4.0/deps/rabbitmq_management/src/rabbit_mgmt_oauth_token_proxy.erl): confirms forwarding of caller-supplied form parameters and client-secret injection.
- [RabbitMQ v4.4.1 token-proxy source](https://raw.githubusercontent.com/rabbitmq/rabbitmq-server/v4.4.1/deps/rabbitmq_management/src/rabbit_mgmt_oauth_token_proxy.erl): confirms `client_credentials` is rejected before forwarding.
- [RabbitMQ v4.4.0 OAuth bootstrap source](https://raw.githubusercontent.com/rabbitmq/rabbitmq-server/v4.4.0/deps/rabbitmq_management/src/rabbit_mgmt_oauth_bootstrap.erl): confirms the public JavaScript bootstrap derives management OAuth settings.
- [ReconTablet feed record](https://recontablet.com/admin/alerts/3b978998-2a90-4924-bd71-0780091f9748): discovery provenance.
- Official ProjectDiscovery search on 2026-11-30: no exact GHSA or RabbitMQ token-proxy PR found. [PR #16932](https://github.com/projectdiscovery/nuclei-templates/pull/16932) concerns a different RabbitMQ OAuth client-secret disclosure.

The management OAuth providers in the completed local lab are controlled mocks that return two common `invalid_client` response styles. They do not establish that every real identity provider returns the same error body.
