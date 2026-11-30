# Isolated RabbitMQ OAuth2 lab

The RabbitMQ services run official affected and fixed versions. Two affected-version services use distinct mock identity-provider responses: HTTP 401 with compact JSON and HTTP 400 with spaced JSON. Both responses report `invalid_client`, and neither provider ever issues a token. The additional `oauth_disabled` service is an affected-version negative control without OAuth2 enabled.

All services use a Docker internal network and no host ports. The only client is the pinned Nuclei scanner in the same Compose project. The provider certificate is generated locally by `generate_lab_cert.sh`; its private key is test-only and excluded from the contribution.

Run `python3 tests/verify.py /absolute/path/to/this/package` from any directory. The runner generates a temporary certificate if needed, starts the services, runs vulnerable and negative checks, records output under `evidence/`, and removes the Compose project. A `401 {"error":"invalid_client"}` response alone is not proof; inspect the provider log to confirm the forbidden grant was forwarded only by the affected service.
