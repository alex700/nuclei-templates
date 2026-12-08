# Apereo CAS passive release-exposure template package

This package contains a Nuclei template that identifies an Apereo CAS 7.3.x
version earlier than 7.3.8.3 when the default login page publicly displays its
version. It does **not** test theme-header expression evaluation or prove RCE.

## Reproduce locally

Prerequisites: Docker Compose v2, Python 3, Linux ARM64-capable Docker runtime,
and sufficient memory for two CAS instances. The published image digests in
`lab/compose.yaml` are used. From the package root, run:

```sh
python3 tests/verify.py "$PWD"
```

The runner starts the affected and fixed official CAS images and an unrelated
HTTP control, waits for healthy `/cas/login` responses, validates the template,
checks expected Nuclei finding counts, saves local raw evidence under
`evidence/<run-id>/`, and takes down only its own Compose project. It does not
delete Docker images or volumes. No credentials or prepared target records are
needed.

`reviewer-evidence/` contains only sanitized summaries. Raw application logs
can contain automatically generated CAS Webflow keys and must remain local.

See `sources.md`, `verification.md`, and `manifest.json` for the evidence scope,
exact versions, hashes, limitations, and source references.
