# OpenKundi

**An open-source Community Organization Management Platform.**

OpenKundi is a web-based platform designed to help Community-Based Organizations (CBOs) manage their members, finances, projects, meetings, activities, documents and organizational operations.

Our initial focus is on Kenyan CBOs, with an architecture designed to support organizations globally.

## Vision

To make reliable, transparent and accessible organizational management technology available to community organizations, regardless of their size or technical resources.

## Core Features

- Organization and membership management
- User accounts, roles and permissions
- Financial management and accountability
- Income, expenses and double-entry accounting
- Financial approval workflows
- Project and activity management
- Meetings, attendance and minutes
- Document management
- Reports and data exports
- Audit trails and activity history
- Offline-capable Progressive Web App
- Multi-organization support

## Architecture

| Component | Technology |
|---|---|
| Frontend | Next.js, TypeScript |
| Backend | Python, FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy |
| Migrations | Alembic |
| Background processing | Celery |
| Coordination and caching | Redis |
| Deployment | Docker and Docker Compose |
| API | REST, JSON, OpenAPI |

## Deployment Models

OpenKundi is designed to support:

1. Hosted multi-tenant deployments.
2. Independent self-hosted deployments.
3. Private organizational installations.

## Project Status

**Current stage:** Incremental implementation. The UI/UX foundation, authentication/organization foundation, governance backend foundation and initial governance frontend integration are implemented.

The approved design is being implemented in explicit blocks. The frontend connects login, password-recovery requests, organization selection, governance structures, meetings, actions and supported decision workflows to the FastAPI API. Account registration, full governance history/detail views and notification read-state controls remain unavailable; no fabricated organization data or mock transaction success is shown.

See [INSTALLATION.md](INSTALLATION.md) for frontend development setup.
Backend setup and health endpoints are documented in [INSTALLATION.md](INSTALLATION.md).
Authentication session, password, CSRF, and external-client behavior are documented in [docs/AUTHENTICATION.md](docs/AUTHENTICATION.md).
Organization registration, membership, workspace selection, and tenant context behavior are documented in [docs/ORGANIZATION_TENANT_ACCESS.md](docs/ORGANIZATION_TENANT_ACCESS.md).
The Block 08 API architecture and OpenAPI 3.1 contract are documented in [docs/API_ARCHITECTURE.md](docs/API_ARCHITECTURE.md) and [docs/openapi.yaml](docs/openapi.yaml). Authentication, organization access, and authorization operations are implemented; other module paths remain design contracts.
The Block 10 logical PostgreSQL design, ER relationships, constraints, and tenant-isolation strategy are documented in [docs/DATABASE_DESIGN.md](docs/DATABASE_DESIGN.md). Block 11 implements SQLAlchemy models and the initial Alembic migration for that schema without business API or service integration.
Organization roles, permission evaluation, role administration, auditor assignment, and audit-event access are documented in [docs/AUTHORIZATION.md](docs/AUTHORIZATION.md). These operations are enforced server-side and remain organization-scoped.
The implementation-ready CBO governance architecture, leadership, meeting, motion, voting, resolution and action-tracking design is documented in [docs/CBO_GOVERNANCE_DESIGN.md](docs/CBO_GOVERNANCE_DESIGN.md). The backend and first frontend workflows are implemented incrementally.
Finalized CBO governance policies, configurable rules, proposed governance permissions, Kenyan legal-source considerations and implementation workflows are documented in [docs/CBO_GOVERNANCE_POLICIES.md](docs/CBO_GOVERNANCE_POLICIES.md). Proposed governance permissions are not active in the authorization catalogue.
The CBO governance database, API, workflow, security and frontend architecture is documented in [docs/CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md](docs/CBO_GOVERNANCE_TECHNICAL_ARCHITECTURE.md). Proposed governance-specific permissions remain inactive.
The Block 18 governance backend is implemented behind the existing active permission catalogue; proposed governance-specific identifiers remain pending approval.
The conservative CBO financial backend foundation is implemented behind inactive proposed finance permission identifiers. Cash-basis source posting, approvals, reversals, ledger reports and reconciliation workflows require owner-approved permission activation and accounting policy decisions before production use.
The `/organization/finance` workspace provides live financial views and permission-gated forms for approved backend operations. Unapproved policies and finance permissions are shown as unavailable rather than exposed as unrestricted actions.
The release-readiness review and remaining production approvals are documented in [CBO_RELEASE_READINESS.md](docs/CBO_RELEASE_READINESS.md).
Controlled test-only CBO pilot preparation, synthetic organization profiles and entry/exit criteria are documented in [CBO_PILOT_PLAN.md](docs/CBO_PILOT_PLAN.md).

## Open Source

OpenKundi is being developed as an independent open-source project with its own identity, repository, documentation and contributor community.

The project license will be published after final license selection and compatibility review.

## Contributions

Contributions will be welcome once the contribution guidelines and development workflow are finalized.

See [CONTRIBUTING.md](CONTRIBUTING.md).

## Security

Security vulnerabilities should be reported privately. Please read [SECURITY.md](SECURITY.md).

## Support

For questions and support, see [SUPPORT.md](SUPPORT.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md).

---

**OpenKundi — Better tools for stronger community organizations.**