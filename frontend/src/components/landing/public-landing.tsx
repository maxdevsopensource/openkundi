"use client";

import Image from "next/image";
import { useEffect, useRef, useState } from "react";
import { Icon } from "@/components/ui/icon";

type Preview = "organization" | "governance" | "finance";

const previewTabs: Array<{ id: Preview; label: string }> = [
  { id: "organization", label: "Organization" },
  { id: "governance", label: "Governance" },
  { id: "finance", label: "Finance" },
];

const faqItems = [
  {
    id: "what-is-openkundi",
    question: "What is OpenKundi?",
    answer:
      "OpenKundi is an open-source Community Organization Management Platform designed for CBOs, self-help groups and welfare associations. It brings membership, governance and financial accountability into one secure, organization-scoped workspace.",
  },
  {
    id: "who-is-it-for",
    question: "Who is OpenKundi designed for?",
    answer:
      "OpenKundi is initially designed for Kenyan Community-Based Organizations (CBOs). The architecture is built to support community organizations globally over time, including self-help groups, youth organizations, welfare associations and local NGOs.",
  },
  {
    id: "is-it-free",
    question: "Is OpenKundi free to use?",
    answer:
      "OpenKundi is an independent open-source project released under the MIT licence. You can self-host it free of charge. A hosted platform option is planned for organizations that prefer a managed deployment.",
  },
  {
    id: "self-hosted",
    question: "Can we self-host OpenKundi?",
    answer:
      "Yes. OpenKundi is built for both hosted and self-hosted deployments using Docker Compose. Organizations that want full data ownership can run their own private installation using the provided configuration and documentation.",
  },
  {
    id: "data-security",
    question: "How does OpenKundi protect our organization's data?",
    answer:
      "OpenKundi enforces organization-level tenant isolation, PostgreSQL Row-Level Security, server-side authorization, HTTP-only cookies and CSRF protection. Each organization's records are scoped and isolated from other tenants. Financial records are immutable once posted and corrections use controlled reversals.",
  },
  {
    id: "current-status",
    question: "What is the current status of OpenKundi?",
    answer:
      "OpenKundi has completed its foundation, authentication, organization management, governance backend and financial backend. The project is currently in controlled CBO pilot preparation. A production release has not yet been authorized.",
  },
];

export function PublicLanding({ appUrl }: { appUrl: string }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [faqOpen, setFaqOpen] = useState(false);
  const [preview, setPreview] = useState<Preview>("organization");
  const faqDropdownRef = useRef<HTMLDivElement>(null);
  const faqTriggerRef = useRef<HTMLButtonElement>(null);

  // Close FAQ dropdown on outside click or focus leaving
  useEffect(() => {
    if (!faqOpen) return;
    function handleOutside(e: MouseEvent | FocusEvent) {
      if (
        faqDropdownRef.current &&
        !faqDropdownRef.current.contains(e.target as Node) &&
        faqTriggerRef.current &&
        !faqTriggerRef.current.contains(e.target as Node)
      ) {
        setFaqOpen(false);
      }
    }
    function handleEscape(e: KeyboardEvent) {
      if (e.key === "Escape") {
        setFaqOpen(false);
        faqTriggerRef.current?.focus();
      }
    }
    document.addEventListener("mousedown", handleOutside);
    document.addEventListener("focusin", handleOutside);
    document.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleOutside);
      document.removeEventListener("focusin", handleOutside);
      document.removeEventListener("keydown", handleEscape);
    };
  }, [faqOpen]);

  function handleFaqSelect(id: string) {
    setFaqOpen(false);
    setMenuOpen(false);
    // Smooth-scroll to the answer
    const el = document.getElementById(`faq-${id}`);
    if (el) {
      el.scrollIntoView({ behavior: "smooth", block: "start" });
      el.focus({ preventScroll: true });
    }
  }

  return (
    <div className="public-site">
      <header className="public-nav">
        <a aria-label="OpenKundi home" className="public-brand" href="#top">
          <Image
            alt=""
            height={40}
            src="/android-chrome-192x192.png"
            width={40}
          />
          <span className="brand__wordmark">
            <span className="brand__wordmark-open">Open</span>
            <span className="brand__wordmark-kundi">Kundi</span>
          </span>
        </a>

        <nav
          aria-label="Public navigation"
          className={`public-nav__links${menuOpen ? " public-nav__links--open" : ""}`}
        >
          <a href="#platform" onClick={() => setMenuOpen(false)}>Platform</a>
          <a href="#organizations" onClick={() => setMenuOpen(false)}>For organizations</a>
          <a href="#security" onClick={() => setMenuOpen(false)}>Security</a>
          <a href="#community" onClick={() => setMenuOpen(false)}>Open source</a>

          {/* FAQ dropdown */}
          <div className="public-faq-nav">
            <button
              ref={faqTriggerRef}
              aria-expanded={faqOpen}
              aria-haspopup="true"
              className={`public-faq-trigger${faqOpen ? " public-faq-trigger--open" : ""}`}
              onClick={() => setFaqOpen((o) => !o)}
              type="button"
            >
              Common questions
              <Icon name="chevron-down" size={14} />
            </button>
            {faqOpen && (
              <div
                ref={faqDropdownRef}
                className="public-faq-dropdown"
                role="menu"
              >
                <p className="public-faq-dropdown__label">Jump to answer</p>
                {faqItems.map((item) => (
                  <button
                    className="public-faq-item"
                    key={item.id}
                    onClick={() => handleFaqSelect(item.id)}
                    role="menuitem"
                    type="button"
                  >
                    {item.question}
                  </button>
                ))}
              </div>
            )}
          </div>
        </nav>

        <div className="public-nav__actions">
          <a
            className="public-button public-button--small public-nav__launch"
            href={appUrl}
            rel="noopener noreferrer"
            target="_blank"
          >
            Launch OpenKundi
            <Icon name="arrow-up-right" size={15} />
          </a>
          <button
            aria-expanded={menuOpen}
            aria-label={menuOpen ? "Close menu" : "Open menu"}
            className="public-menu"
            onClick={() => setMenuOpen((open) => !open)}
            type="button"
          >
            <Icon name={menuOpen ? "close" : "menu"} size={20} />
          </button>
        </div>
      </header>

      <main id="top">
        {/* ── HERO ───────────────────────────────────────────── */}
        <section className="public-hero">
          <div className="public-hero__grid">
            <div className="public-hero__copy">
              <p className="public-eyebrow">
                <span aria-hidden="true" />
                Built for community organizations
              </p>
              <h1>Stronger organizations start with a trusted record.</h1>
              <p className="public-hero__lede">
                OpenKundi brings membership, governance and financial accountability into one
                clear, secure workspace built for CBOs.
              </p>
              <div className="public-hero__actions">
                <a
                  className="public-button"
                  href={appUrl}
                  rel="noopener noreferrer"
                  target="_blank"
                >
                  Launch OpenKundi
                  <Icon name="arrow-up-right" size={17} />
                </a>
                <a className="public-text-link" href="#platform">
                  Explore the platform
                  <span aria-hidden="true">↓</span>
                </a>
              </div>
              <p className="public-status">
                <span aria-hidden="true" />
                Open-source foundation · CBO pilot preparation
              </p>
            </div>

            <div className="public-preview" aria-label="OpenKundi product preview">
              <div className="public-preview__glow" aria-hidden="true" />
              <div className="public-preview__window">
                <div className="public-preview__bar">
                  <div className="public-preview__dots" aria-hidden="true">
                    <span /><span /><span />
                  </div>
                  <span>OpenKundi workspace</span>
                  <span className="public-preview__secure">Secure</span>
                </div>
                <div className="public-preview__body">
                  <aside className="public-preview__sidebar">
                    <Image alt="" height={28} src="/android-chrome-192x192.png" width={28} />
                    <span className="public-preview__side active"><Icon name="grid" size={14} /></span>
                    <span className="public-preview__side"><Icon name="user" size={14} /></span>
                    <span className="public-preview__side"><Icon name="governance" size={14} /></span>
                    <span className="public-preview__side"><Icon name="finance" size={14} /></span>
                  </aside>
                  <div className="public-preview__content">
                    <div className="public-preview__heading">
                      <div>
                        <span>Organization workspace</span>
                        <strong>Umoja Community Trust</strong>
                      </div>
                      <span className="public-preview__status">Active</span>
                    </div>
                    <div className="public-preview__stats">
                      <div>
                        <span>Members</span>
                        <strong>84</strong>
                        <small>All records</small>
                      </div>
                      <div>
                        <span>Meetings</span>
                        <strong>12</strong>
                        <small>Accounted for</small>
                      </div>
                      <div>
                        <span>Ledger</span>
                        <strong>Balanced</strong>
                        <small>Current period</small>
                      </div>
                    </div>
                    <div className="public-preview__panels">
                      <div className="public-preview__chart">
                        <div className="public-preview__chart-head">
                          <span>Financial overview</span>
                          <span>Current period</span>
                        </div>
                        <div className="public-preview__bars" aria-hidden="true">
                          <i style={{ height: "36%" }} />
                          <i style={{ height: "54%" }} />
                          <i style={{ height: "48%" }} />
                          <i style={{ height: "73%" }} />
                          <i style={{ height: "62%" }} />
                          <i style={{ height: "82%" }} />
                          <i style={{ height: "68%" }} />
                        </div>
                      </div>
                      <div className="public-preview__activity">
                        <strong>Recent activity</strong>
                        <div><span className="public-preview__check"><Icon name="check" size={10} /></span><p>Minutes approved<small>Today</small></p></div>
                        <div><span className="public-preview__dot" /><p>Contribution recorded<small>2h ago</small></p></div>
                        <div><span className="public-preview__dot blue" /><p>Meeting scheduled<small>Yesterday</small></p></div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* ── PROOF STRIP ────────────────────────────────────── */}
        <section className="public-proof" aria-label="OpenKundi foundations">
          <p>Designed around accountable operations</p>
          <div>
            <span>Member records</span>
            <span>Governance history</span>
            <span>Financial traceability</span>
            <span>Tenant isolation</span>
          </div>
        </section>

        {/* ── CHALLENGES ─────────────────────────────────────── */}
        <section className="public-challenges" id="platform">
          <div className="public-section-heading">
            <p className="public-kicker">One trusted system</p>
            <h2>Community work is complex. Keeping the record should not be.</h2>
          </div>
          <div className="public-challenges__grid">
            <article>
              <span className="public-index">01</span>
              <h3>Records scattered across systems</h3>
              <p>Members, meetings and money are often tracked in disconnected tools or documents.</p>
            </article>
            <article>
              <span className="public-index">02</span>
              <h3>Accountability is difficult to show</h3>
              <p>Decisions and financial activity need clear ownership, evidence and history.</p>
            </article>
            <article>
              <span className="public-index">03</span>
              <h3>Work should remain accessible</h3>
              <p>Officers and members need a clear experience across desktop and mobile devices.</p>
            </article>
          </div>
          <div className="public-solution">
            <p className="public-kicker public-kicker--light">The OpenKundi approach</p>
            <p>Connect the organization, its decisions and its financial record in an organization-scoped workspace.</p>
          </div>
        </section>

        {/* ── PLATFORM SERVICES (tabbed) ─────────────────────── */}
        <section className="public-services">
          <div className="public-section-heading public-section-heading--dark">
            <p className="public-kicker">Core platform</p>
            <h2>Three connected services.<br />One accountable organization.</h2>
          </div>
          <div className="public-service-tabs" role="tablist" aria-label="Platform services">
            {previewTabs.map((tab) => (
              <button
                aria-selected={preview === tab.id}
                className={preview === tab.id ? "active" : ""}
                key={tab.id}
                onClick={() => setPreview(tab.id)}
                role="tab"
                type="button"
              >
                {tab.label}
              </button>
            ))}
          </div>
          <div className="public-service-stage">
            {preview === "organization" && (
              <div className="public-service-demo" role="tabpanel">
                <div className="public-service-demo__copy">
                  <span>Organization management</span>
                  <h3>Keep every member and role in context.</h3>
                  <p>Manage the organization profile, memberships and workspace access through one tenant-scoped system.</p>
                  <ul>
                    <li><Icon name="check" size={14} /> Organization and membership records</li>
                    <li><Icon name="check" size={14} /> Active member and role access</li>
                    <li><Icon name="check" size={14} /> Workspace and audit context</li>
                  </ul>
                </div>
                <div className="public-mini-demo">
                  <div className="public-mini-demo__top"><span>Members</span><button type="button">Add member</button></div>
                  {["A. Wanjiku", "J. Otieno", "M. Njeri"].map((name, index) => (
                    <div className="public-mini-demo__row" key={name}>
                      <span>{name.slice(0, 1)}</span>
                      <p><strong>{name}</strong><small>{index === 0 ? "Treasurer" : index === 1 ? "Secretary" : "Member"}</small></p>
                      <b>Active</b>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {preview === "governance" && (
              <div className="public-service-demo" role="tabpanel">
                <div className="public-service-demo__copy">
                  <span>Governance & accountability</span>
                  <h3>Turn organizational decisions into a durable record.</h3>
                  <p>Connect leadership, meetings, attendance, motions and resolutions in an organized governance workspace.</p>
                  <ul>
                    <li><Icon name="check" size={14} /> Structures and leadership</li>
                    <li><Icon name="check" size={14} /> Meetings and attendance</li>
                    <li><Icon name="check" size={14} /> Actions and resolutions</li>
                  </ul>
                </div>
                <div className="public-mini-demo public-mini-demo--timeline">
                  <div className="public-mini-demo__top"><span>Governance timeline</span><b>Draft</b></div>
                  {["Annual meeting convened", "Quorum confirmed", "Resolution recorded", "Action assigned"].map((item, index) => (
                    <div className="public-timeline-row" key={item}>
                      <span>{index + 1}</span>
                      <p><strong>{item}</strong><small>{index === 3 ? "Responsible member" : "Governance record"}</small></p>
                    </div>
                  ))}
                </div>
              </div>
            )}
            {preview === "finance" && (
              <div className="public-service-demo" role="tabpanel">
                <div className="public-service-demo__copy">
                  <span>Financial management</span>
                  <h3>Make every transaction explainable.</h3>
                  <p>Track contributions, income, expenditures, approvals and reconciliations with server-generated accounting records.</p>
                  <ul>
                    <li><Icon name="check" size={14} /> Ledger and reports</li>
                    <li><Icon name="check" size={14} /> Approval separation</li>
                    <li><Icon name="check" size={14} /> Reversals and reconciliation</li>
                  </ul>
                </div>
                <div className="public-mini-demo public-mini-demo--finance">
                  <div className="public-mini-demo__top"><span>Account ledger</span><b>Balanced</b></div>
                  {[
                    ["Community contribution", "KES 12,500"],
                    ["Meeting expenditure", "KES 4,200"],
                    ["Grant income", "KES 30,000"],
                  ].map(([label, amount]) => (
                    <div className="public-ledger-row" key={label}><p><strong>{label}</strong><small>Server-recorded</small></p><b>{amount}</b></div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </section>

        {/* ── WORKFLOW ───────────────────────────────────────── */}
        <section className="public-workflow" id="organizations">
          <div className="public-section-heading">
            <p className="public-kicker">Built for real operations</p>
            <h2>From setup to accountable action.</h2>
          </div>
          <div className="public-workflow__grid">
            {[
              ["01", "Set up the organization", "Create the workspace, invite members and define authorized roles."],
              ["02", "Record the work", "Bring membership, governance and financial activity into the same operating context."],
              ["03", "Review and approve", "Separate responsibilities and preserve a traceable decision history."],
              ["04", "Report with confidence", "Review the resulting organization, governance and financial record."],
            ].map(([number, title, text]) => (
              <article key={number}>
                <span>{number}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
          <div className="public-markets">
            {[
              ["CBOs", "Governance, membership and organizational accountability."],
              ["Chamas", "The same foundation for future contribution and group workflows."],
              ["Self-help groups", "A future experience for coordinated community activity."],
            ].map(([title, text]) => (
              <article key={title}>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        {/* ── SECURITY ───────────────────────────────────────── */}
        <section className="public-security" id="security">
          <div className="public-security__copy">
            <p className="public-kicker public-kicker--light">Security & accountability</p>
            <h2>Authorization is a system boundary, not a screen preference.</h2>
            <p>OpenKundi is designed around tenant isolation, active membership, server-side permissions and auditable financial records.</p>
          </div>
          <div className="public-security__grid">
            {[
              ["Tenant isolation", "Organization-scoped records and PostgreSQL RLS foundations."],
              ["Secure sessions", "HTTP-only cookies and CSRF-aware state changes."],
              ["Financial integrity", "Server-generated balanced postings and immutable history."],
              ["Audit visibility", "Traceable actions, approvals and operational changes."],
            ].map(([title, text]) => (
              <article key={title}>
                <span><Icon name="check" size={15} /></span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        {/* ── OPEN SOURCE ────────────────────────────────────── */}
        <section className="public-community" id="community">
          <div>
            <p className="public-kicker">Open source</p>
            <h2>Build stronger community infrastructure in the open.</h2>
            <p>OpenKundi is an independent open-source project shaped for Kenyan CBOs and adaptable to organizations worldwide.</p>
          </div>
          <a
            className="public-button public-button--outline"
            href="https://github.com/maxdevsopensource/openkundi"
            rel="noopener noreferrer"
            target="_blank"
          >
            View repository
            <Icon name="arrow-up-right" size={16} />
          </a>
        </section>

        {/* ── ROADMAP ────────────────────────────────────────── */}
        <section className="public-roadmap">
          <div className="public-section-heading">
            <p className="public-kicker">Current status</p>
            <h2>Moving from a validated foundation toward controlled organizational testing.</h2>
          </div>
          <div className="public-roadmap__grid">
            {[
              ["Foundation", "Complete", "Frontend, authentication, organizations and tenant context"],
              ["Governance", "In progress", "Backend foundations, policies and workspace integration"],
              ["Finance", "In progress", "Backend foundation and permission-gated frontend"],
              ["Release", "Not ready", "Production approvals, backup recovery and monitoring"],
            ].map(([title, status, text]) => (
              <article key={title}>
                <span className={status === "Complete" ? "complete" : ""}>{status}</span>
                <h3>{title}</h3>
                <p>{text}</p>
              </article>
            ))}
          </div>
        </section>

        {/* ── FAQ ────────────────────────────────────────────── */}
        <section className="public-faq" id="faq" aria-label="Common questions">
          <div className="public-section-heading">
            <p className="public-kicker">Common questions</p>
            <h2>Everything you need to know about OpenKundi.</h2>
          </div>
          <div className="public-faq__grid">
            {faqItems.map((item) => (
              <article
                className="public-faq__item"
                id={`faq-${item.id}`}
                key={item.id}
                tabIndex={-1}
              >
                <h3 className="public-faq__q">{item.question}</h3>
                <p className="public-faq__a">{item.answer}</p>
              </article>
            ))}
          </div>
        </section>

        {/* ── FINAL CTA ──────────────────────────────────────── */}
        <section className="public-final">
          <div>
            <p className="public-kicker public-kicker--light">OpenKundi</p>
            <h2>Give every decision and every record a trusted place.</h2>
          </div>
          <a
            className="public-button public-button--light"
            href={appUrl}
            rel="noopener noreferrer"
            target="_blank"
          >
            Launch OpenKundi
            <Icon name="arrow-up-right" size={17} />
          </a>
        </section>
      </main>

      {/* ── FOOTER ─────────────────────────────────────────── */}
      <footer className="public-footer">
        <div className="public-footer__inner">
          <div className="public-footer__col public-footer__col--brand">
            <div className="public-footer__brand-row">
              <a aria-label="OpenKundi home" className="public-footer__logo" href="#top">
                <Image alt="OpenKundi" height={180} src="/logob.png" width={180} />
              </a>
              <p className="public-footer__tagline">
                Community organization management.<br />
                Open-source. Self-hostable. Accountable.
              </p>
            </div>
          </div>

          <div className="public-footer__col">
            <p className="public-footer__col-heading">Platform</p>
            <nav aria-label="Footer navigation">
              <a href="#platform">Platform overview</a>
              <a href="#organizations">For organizations</a>
              <a href="#security">Security</a>
              <a href="#community">Open source</a>
              <a href="#faq">Common questions</a>
            </nav>
          </div>

          <div className="public-footer__col">
            <p className="public-footer__col-heading">Project</p>
            <nav aria-label="Project links">
              <a
                href="https://github.com/maxdevsopensource/openkundi"
                rel="noopener noreferrer"
                target="_blank"
              >
                GitHub repository
                <Icon name="arrow-up-right" size={11} />
              </a>
              <a href="#roadmap">Roadmap</a>
            </nav>
          </div>
        </div>

        <div className="public-footer__bottom">
          <p>© 2026 OpenKundi. Independent open-source project.</p>
          <p className="public-footer__attr">
            Built by{" "}
            <a
              href="https://maxdevs-hub.vercel.app/"
              rel="noopener noreferrer"
              target="_blank"
            >
              MaxDevs
            </a>
          </p>
        </div>
      </footer>
    </div>
  );
}
