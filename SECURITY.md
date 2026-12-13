# Security Policy

## Reporting a Vulnerability

Please do not open a public GitHub issue for security vulnerabilities. Report the issue privately to the repository maintainers and include a description, reproduction steps, impact, and any suggested mitigation.

## Scope

In scope: API authentication and authorization, API routes, frontend application, dependencies, and deployment/container configuration.

## Security Design and Operational Limitations

- **Authentication:** API routes require a configured bearer key. Anonymous access is available only outside production when `GODMODE_ALLOW_ANONYMOUS=true` is explicitly set.
- **Rate limiting:** The current limiter uses process-local memory. Counters reset on restart and are not shared across replicas. Use a shared Redis-backed limiter for multi-instance production deployments.
- **Dataset collection:** Collection is opt-in and uses best-effort pattern-based redaction across stored string fields. This does not guarantee that all personal, confidential, or sensitive information is removed.
- **Dataset deletion:** The delete endpoint removes an entry from the active in-memory buffer only. It cannot retract data already exported or published to an external dataset.
- **Container:** The Hugging Face Docker image runs as a non-root user and installs curl for its health check.
- **Secrets:** Store API keys in the deployment platform's secret manager. Never commit credentials.

## Production Checklist

1. Set `NODE_ENV=production`.
2. Configure a strong `GODMODE_API_KEY` or `GODMODE_API_KEYS` secret.
3. Never enable anonymous access in production.
4. Configure a shared rate limiter before scaling to multiple replicas.
5. Review dataset publication, retention, and deletion requirements before enabling automatic publishing.
