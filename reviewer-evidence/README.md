# Reviewer evidence: passive CAS release observation

The official CAS 7.3.8.2 image exposed version `7.3.8.2` on its default
`/cas/login` page and produced one Nuclei finding. The official fixed 7.3.8.3
image returned a healthy HTTP 200 login page and produced zero findings. An
unrelated HTTP control exposed the same version-shaped HTML element without
the CAS product marker and produced zero findings.

This validates the passive version matcher only. No theme-header expression
execution was demonstrated. Target-specific logs, flow-state tokens, and
auto-generated CAS cryptographic keys are intentionally excluded.

Run the package's `python3 tests/verify.py <package path>` to reproduce the
checks. Official image digests and scanner version are in `manifest.json`.
