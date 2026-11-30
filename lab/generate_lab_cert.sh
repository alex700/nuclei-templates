#!/bin/sh
set -eu
cd "$(dirname "$0")"
mkdir -p certs
/usr/bin/openssl req -x509 -newkey rsa:2048 -nodes \
  -keyout certs/oidc.key -out certs/oidc.crt \
  -subj '/CN=oidc' -addext 'subjectAltName=DNS:oidc,DNS:oidc-spaced' -days 30
chmod 600 certs/oidc.key
