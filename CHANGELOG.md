# Changelog

All notable changes to OpenKundi will be documented in this file.

The project will follow Semantic Versioning where applicable.

Format:

`MAJOR.MINOR.PATCH`

- MAJOR: Breaking changes.
- MINOR: New backward-compatible functionality.
- PATCH: Backward-compatible bug fixes.

## [Unreleased]

### Added

- Responsive Next.js application shell with separate platform and workspace navigation.
- Workspace switcher, account menu, notifications, breadcrumbs and light/dark theme control.
- Dashboard, organization selection, profile and settings empty states without fabricated organization data.
- Login, registration and password recovery previews that do not transmit or persist credentials.
- Reusable UI primitives and frontend component tests.
- OpenKundi logo assets in the application header, sidebar footer and site metadata.
- Navigation popovers now dismiss on outside interaction, focus leaving, or Escape.
- Added the Block 08 API architecture, endpoint inventory, security contract, and OpenAPI 3.1 design.
- Added the Block 09 FastAPI foundation with application factory, environment validation, standardized errors, security headers, correlation IDs, structured logging, health checks, and isolated backend tests.
- Added the Block 10 PostgreSQL database architecture, logical schema, Mermaid ER diagram, indexing strategy, and tenant-isolation design.
- Added the Block 11 SQLAlchemy model foundation, initial PostgreSQL migration, RLS policies, transaction tenant context, and PostgreSQL-specific database tests.
- Added the Block 12 authentication foundation with Argon2id passwords, secure browser sessions, CSRF protection, password recovery/reset, session revocation, external-token rotation, rate limiting, and authentication audit events.
- Added the Block 13 organization registration, active membership validation, workspace listing/selection, tenant RLS context, initial administrator role assignment, and organization membership lifecycle foundations.
- Added the Block 14 organization permission catalog, system/custom roles, RLS-scoped permission evaluation, role and membership assignment APIs, narrow auditor assignment, audit-event read access, audit events, and PostgreSQL authorization tests.
- Added the Block 15 CBO governance architecture and workflow design, including configurable leadership, meetings, attendance, quorum, motions, voting, resolutions, action tracking, governance permissions, state transitions, and audit requirements. This block is design-only.
- Added the Block 16 CBO governance policy finalization, including leadership, succession, term, quorum, proxy, voting, minutes, resolution, action-evidence, proposed permission, Kenyan legal-source, decision-matrix, and workflow policies. This block is design-only.
- Added the Block 17 CBO governance technical architecture, including database reuse and missing entities, proposed API schemas and endpoints, permission mappings, workflow transactions, RLS and audit requirements, notifications, frontend requirements and implementation sequencing. This block is design-only.
- Added the Block 18 CBO governance backend foundation, models and migration support for governance structures, leadership requests, meetings, attendance, quorum, motions, ballots, resolutions and actions. Governance-specific proposed permissions remain inactive.
- Added the initial Block 19 governance workspace with live structure, position, meeting and action data; supported meeting, quorum, motion, voting and resolution operations use the existing API contract.
- Added the OpenKundi animated loading treatment, full-height notification drawer, API error handling, CSRF-aware cookie requests, workspace selection, and frontend login/password-recovery API calls.
- Added the documented current-account notification listing endpoint with active-membership filtering and pagination; read-state mutation remains unavailable.
- Added the Block 21 CBO financial backend foundation for settings, chart of accounts, periods, contributions, income, expenses, payment approvals/execution, reversals, ledger reporting and reconciliations. Proposed finance permissions remain inactive and accrual posting/manual journal posting remain deferred.
- Added the Block 22 CBO financial workspace with overview, contribution and income, payment and approval, accounting, reconciliation and reversal views. Mutations are permission-gated, idempotency-aware and remain unavailable until proposed finance permissions are activated.
- Added the Block 23 release-readiness report, Playwright desktop/mobile smoke setup and full-suite validation documentation.
- Added Block 24 controlled CBO pilot preparation, synthetic organization profiles, structured acceptance scenarios and a permission/policy approval register. Added a permission-safe organization onboarding checklist.
- Added Block 25 public landing page CSS. Implemented the full Supabase-inspired design for the OpenKundi landing page using OpenKundi's navy and green brand palette. Covers all public-* class names: dark hero section with subtle grid texture and animated status indicator, product preview mock browser window with sidebar, stat cards, bar chart and activity list, proof strip, challenges and solution sections, three-tab platform services section with organization/governance/finance mini-demos, four-step workflow section, security feature grid, open-source community section, roadmap status cards, final CTA section and footer. Fully responsive with breakpoints at 1040px, 860px, 760px (mobile navigation drawer), 640px and 420px. All landing CSS is scoped under .public-site and isolated from the application shell.
- Extended Block 25 with FAQ dropdown navigation, MaxDevs developer attribution, mobile nav refinements and smooth section transitions. Added a click-toggled "Common questions" nav dropdown with six Q&A items, keyboard navigation, focus trapping and smooth scroll-to-answer. Added a dedicated FAQ section before the final CTA. Restructured the footer into a three-column grid (brand and tagline, platform navigation, project links) with a bottom attribution row crediting MaxDevs with a link to https://maxdevs-hub.vercel.app/. The "Launch OpenKundi" button is hidden on mobile navigation so the hero CTA remains the primary entry point on small screens. Section backgrounds now transition through gradient blends rather than hard borders, replacing border-top and border-bottom dividers across all major sections with layered pseudo-element gradients. Production build verified clean, TypeScript check passed, all 25 frontend tests pass with no regressions.
- Revised Block 25 footer and visual fixes: removed gradient section transition overlays after visual regression; restored original clean border treatment between sections. Footer logo updated to logob.png, wordmark text removed, logo displayed at 180×180 with white background for visibility on the dark footer. Logo and tagline arranged side by side in a horizontal brand row. Production build verified clean, all 25 tests pass.
- Added Block 26 CBO pilot environment and synthetic data preparation. Created `backend/app/services/pilot_seed.py`: a deterministic, idempotent, production-refused seeder for three pilot organizations (PILOT-NORTH-SYNTH-01 / 8 members, PILOT-COAST-SYNTH-02 / 25 members, PILOT-URBAN-SYNTH-03 / 60 members). Each organization is seeded with: 5 role users plus general member accounts, all system RBAC roles and active-catalog permissions only, finance settings, chart of 9 accounts, one open Q4 2026 period, 3 posted contributions with balanced journal entries, 1 income record, 1 expense record, 1 pending payment request with approval instance and no-self-approval assignment, governance structure/body/positions/assignment/quorum rule, and a completed meeting with agenda, attendance, resolution and action item. Seeder uses UUID5 deterministic IDs, `ON CONFLICT DO NOTHING` on every insert, and a `pilot_seed_markers` table for per-organization idempotency. Created `backend/tests/test_pilot_seed.py` with 37 tests covering production-environment guard, deterministic UUID stability, permission catalog constraints, seed data policy, financial integrity contract, and PostgreSQL integration tests for idempotency, tenant isolation (RLS), membership boundaries, role/permission enforcement, financial record integrity, and no-self-approval structure. Updated `docs/CBO_PILOT_PLAN.md` section 12 with synthetic fixture architecture, pilot user accounts, seeding commands, data verification queries, database reset procedure, required environment variables and security limitations. Ruff, Mypy and `git diff --check` all pass. Backend test suite: 46 passed, 48 skipped (all PostgreSQL-gated; pass with `OPENKUNDI_RUN_POSTGRES_TESTS=1`).

## [0.1.0] - Not released

Initial development release placeholder.

No production release has been published yet.

---

Future changes should be grouped under:

- Added
- Changed
- Deprecated
- Removed
- Fixed
- Security