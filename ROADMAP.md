# OpenKundi Development Roadmap

This roadmap outlines the planned development direction of OpenKundi.

Milestones may change as development progresses and community feedback is received.

## Phase 1 — Project Foundation

- [ ] Finalize project documentation.
- [ ] Prepare development environment.
- [ ] Establish GitHub repository.
- [ ] Configure development standards.
- [ ] Configure automated testing.
- [ ] Establish CI workflows.
- [ ] Prepare Docker development environment.

## Phase 2 — Core Architecture

- [x] Initialize Next.js frontend shell and UI/UX foundation.
- [x] Initialize FastAPI backend foundation.
- [ ] Configure PostgreSQL runtime implementation.
- [x] Document PostgreSQL database architecture and logical schema.
- [ ] Configure SQLAlchemy.
- [ ] Configure Alembic migrations.
- [ ] Configure Redis.
- [ ] Configure Celery.
- [ ] Implement API versioning.
- [ ] Establish structured logging.
- [x] Document the API architecture and request/response contract.

## Phase 3 — Identity and Organization Management

- [x] User authentication foundation.
- [x] Secure browser session and external-token foundation.
- [x] Organization registration and initial administrator membership.
- [x] Organization membership validation and workspace selection.
- [x] Organization invitations and role/permission administration foundation.
- [x] Multi-organization membership foundations.
- [x] Organization-level tenant context and RLS foundations.

## Phase 4 — Core CBO Modules

- [ ] Member management.
- [ ] Financial management.
- [ ] Financial approval workflows.
- [ ] Projects and activities.
- [ ] Meetings and attendance.
- [ ] Minutes and resolutions.
- [ ] CBO governance structures and leadership lifecycle design.
- [ ] Configurable motions, voting, resolutions and action tracking design.
- [x] CBO governance policy finalization and legal-source review.
- [x] CBO governance technical architecture design.
- [ ] CBO governance backend workflows and dedicated governance permission activation.
- [ ] Document management.
- [ ] Audit trails.

## Phase 5 — Reporting and Offline Support

- [ ] Financial reports.
- [ ] Project reports.
- [ ] Membership reports.
- [ ] PDF, CSV and Excel exports.
- [ ] Progressive Web App.
- [ ] IndexedDB offline storage.
- [ ] Synchronization workflows.
- [ ] Conflict resolution.

## Phase 6 — Security and Quality

- [ ] Automated security checks.
- [x] Backend organization authorization and role-isolation testing.
- [ ] Tenant isolation testing.
- [ ] Financial integrity testing.
- [ ] Performance testing.
- [ ] Accessibility testing.
- [ ] Backup and recovery testing.

## Phase 7 — Deployment and Release

- [ ] Docker Compose deployment.
- [ ] Self-hosting documentation.
- [ ] Hosted deployment preparation.
- [ ] Production configuration.
- [ ] Monitoring and observability.
- [ ] Initial public release.
- [ ] Contributor onboarding.

## Future Development

- Localization and Kiswahili support.
- Additional reporting capabilities.
- More integrations.
- Advanced analytics.
- Additional deployment options.
- Kubernetes deployment support.

**Note:** A roadmap item is not a delivery commitment until it is formally scheduled and approved.