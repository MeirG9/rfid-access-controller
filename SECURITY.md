# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately via GitHub Security Advisories (**Security → Report a vulnerability**) instead of opening a public issue.

## Hardening Guidelines

- Never commit `arduino/config.h` or `.env` files containing Wi-Fi passwords or API keys.
- Enable `API_KEY` on the FastAPI backend and terminate TLS at a reverse proxy for any network beyond a trusted local VLAN.
- The backend container runs as a non-root user (`UID 10001`) with `no-new-privileges:true`.
