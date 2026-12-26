# Security Policy

Security is a fundamental requirement of OpenKundi.

The platform may process sensitive organizational, membership, financial and administrative information. Security issues must therefore be handled responsibly.

## Reporting a Vulnerability

Do not publish sensitive security vulnerabilities in public GitHub issues.

Report suspected vulnerabilities privately using the security contact published by the project maintainers.

**Security contact:** [Add official security reporting email or private reporting channel]

Include the following information where possible:

- Description of the vulnerability.
- Affected component or endpoint.
- Steps to reproduce the issue.
- Potential impact.
- Suggested mitigation, if known.

Do not include real user credentials, personal records or confidential organizational data.

## Security Priorities

OpenKundi prioritizes:

- Authentication and account security.
- Backend authorization.
- Multi-tenant data isolation.
- Protection of financial records.
- Secure session management.
- Input validation.
- API security.
- Private document storage.
- Secure file uploads.
- Database security.
- Backup protection.
- Dependency vulnerability management.
- Audit logging.

## Responsible Disclosure

Please allow maintainers reasonable time to investigate and address reported vulnerabilities before public disclosure.

The project will work toward a documented vulnerability response and disclosure timeline.

## Security Development Principles

- Never commit secrets or credentials.
- Never trust client-supplied organization identifiers.
- Enforce permissions on the backend.
- Use secure HTTP-only cookies for browser sessions.
- Protect state-changing requests against CSRF.
- Use short-lived credentials for API clients.
- Apply tenant-scoped database access.
- Validate and restrict uploaded files.
- Protect backups and private documents.
- Log security-relevant events without exposing sensitive information.

## Release Policy

Critical or high-severity unresolved vulnerabilities must block releases.

Critical financial-integrity failures and tenant-isolation failures must never be waived.

## Supported Versions

A formal supported-version policy will be published when the project begins releasing versions.

## Scope

This policy covers OpenKundi's official repositories, applications, APIs and maintained deployment components.