"use client";

import Link from "next/link";
import Image from "next/image";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api";
import { DevDashboardAccess } from "@/components/auth/dev-dashboard-access";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";
import { Field } from "@/components/ui/field";

type AuthMode = "login" | "register" | "recovery";

const copy: Record<AuthMode, { title: string; description: string; action: string }> = {
  login: {
    title: "Welcome back",
    description: "Sign in to continue to your organization workspace.",
    action: "Sign in",
  },
  register: {
    title: "Create your account",
    description: "Create a pending OpenKundi account.",
    action: "Create account",
  },
  recovery: {
    title: "Reset your password",
    description: "Enter your account email to request password recovery.",
    action: "Request reset link",
  },
};

export function AuthForm({ mode }: { mode: AuthMode }) {
  const router = useRouter();
  const formRef = useRef<HTMLFormElement>(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [registered, setRegistered] = useState(false);
  const pageCopy = copy[mode];

  async function handleContinue() {
    setMessage("");
    setError("");
    if (!formRef.current?.reportValidity()) {
      return;
    }

    const formData = new FormData(formRef.current);
    setSubmitting(true);
    try {
      if (mode === "register") {
        const result = await apiRequest<{
          data: { id: string; email: string; full_name: string; status: string };
        }>("/auth/register", {
          method: "POST",
          body: JSON.stringify({
            email: formData.get("email"),
            password: formData.get("password"),
            full_name: formData.get("name"),
          }),
        });
        if (result.data.status !== "pending_verification") {
          throw new ApiError(
            "Registration returned an unexpected account status. Contact support before attempting to sign in.",
            502,
          );
        }
        setRegistered(true);
        setMessage(
          "Your account was created and is pending verification. The backend does not send or confirm verification emails, and required policy acceptance was not recorded. You cannot sign in or access a workspace until those requirements are implemented and completed.",
        );
      } else if (mode === "login") {
        await apiRequest("/auth/login", {
          method: "POST",
          body: JSON.stringify({
            email: formData.get("email"),
            password: formData.get("password"),
          }),
        });
        router.push("/organizations");
        router.refresh();
      } else {
        const result = await apiRequest<{ data: { message: string } }>("/auth/password-recovery", {
          method: "POST",
          body: JSON.stringify({ email: formData.get("email") }),
        });
        setMessage(result.data.message);
      }
    } catch (caught) {
      setError(caught instanceof ApiError
        ? caught.message
        : "The request could not be completed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <main className="auth-layout">
      <aside aria-label="OpenKundi community platform" className="auth-brand">
        <div className="auth-brand__intro">
          <p className="auth-brand__eyebrow">COMMUNITY-LED ORGANIZATION MANAGEMENT</p>
          <h2>Stronger communities start with shared trust.</h2>
          <p>
            Coordinate your organization, strengthen governance, and steward resources with clarity.
          </p>
        </div>
        <div aria-hidden="true" className="auth-brand__illustration">
          <svg viewBox="0 0 440 230" xmlns="http://www.w3.org/2000/svg">
            <path d="M91 115h106m46 0h105M220 54v122" />
            <rect height="82" rx="20" width="92" x="42" y="74" />
            <rect height="82" rx="20" width="92" x="174" y="20" />
            <rect height="82" rx="20" width="92" x="174" y="128" />
            <rect height="82" rx="20" width="92" x="306" y="74" />
            <circle cx="88" cy="105" r="10" />
            <path d="M67 139c2-13 11-20 21-20s19 7 21 20" />
            <path d="m204 61 12 12 21-24" />
            <path d="M202 166h36m-36 13h25m-25 13h31" />
            <circle cx="352" cy="102" r="7" />
            <circle cx="378" cy="89" r="7" />
            <circle cx="377" cy="119" r="7" />
            <path d="m358 99 14-7m-14 13 13 11" />
          </svg>
        </div>
        <ul className="auth-brand__pillars">
          <li>Community collaboration</li>
          <li>Accountable governance</li>
          <li>Transparent stewardship</li>
        </ul>
        <p className="auth-brand__tagline">Empowering Communities Through Technology</p>
      </aside>

      <div className="auth-layout__panel">
        <section aria-labelledby="auth-heading" className="auth-card card">
          <span aria-hidden="true" className="auth-card__pin">
            <span className="auth-card__pin-needle" />
            <span className="auth-card__pin-head" />
          </span>
          <div className="auth-card__heading">
            <div className="auth-card__brand">
              <Image
                alt=""
                className="brand__mark-image"
                height={36}
                src="/android-chrome-192x192.png"
                width={36}
              />
              <p className="eyebrow brand__wordmark">
                <span className="brand__wordmark-open">Open</span>
                <span className="brand__wordmark-kundi">Kundi</span>
              </p>
            </div>
            <p className="auth-card__tagline">Empowering Communities Through Technology</p>
            <h1 id="auth-heading">{pageCopy.title}</h1>
            <p>{pageCopy.description}</p>
          </div>
          {mode !== "login" && !(mode === "register" && registered) && (
            <Feedback role="note">
              {mode === "register"
                ? "Registration creates a pending account only. Email verification and recorded acceptance of applicable OpenKundi and organization policies are not implemented. This form will not mark either requirement complete or grant workspace access."
                : "Password recovery sends an account-safe request; the service will not reveal whether an email is registered."}
            </Feedback>
          )}
          {mode === "register" && registered ? (
            <Feedback kind="success">{message}</Feedback>
          ) : (
            <form
              className="auth-form"
              noValidate
              onSubmit={(event) => {
                event.preventDefault();
                void handleContinue();
              }}
              ref={formRef}
            >
              {mode === "register" && (
                <Field
                  autoComplete="name"
                  id="full-name"
                  label="Full name"
                  name="name"
                  required
                />
              )}
              <Field
                autoComplete="email"
                id="email"
                label="Email address"
                name="email"
                required
                type="email"
              />
              {mode !== "recovery" && (
                <Field
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                  id="password"
                  label="Password"
                  name="password"
                  minLength={mode === "register" ? 12 : undefined}
                  hint={mode === "register" ? "At least 12 characters (the current backend default)." : undefined}
                  required
                  type="password"
                />
              )}
              <Button className="auth-form__submit" disabled={submitting} type="submit">
                {submitting ? (mode === "register" ? "Creating account…" : "Please wait…") : pageCopy.action}
              </Button>
            </form>
          )}
          {message && mode !== "register" && <Feedback kind="success">{message}</Feedback>}
          {error && <Feedback kind="error">{error}</Feedback>}
          {mode === "login"
            && process.env.NODE_ENV === "development"
            && process.env.NEXT_PUBLIC_DEV_DASHBOARD_BOOTSTRAP_ENABLED === "true"
            && <DevDashboardAccess />}
          {!(mode === "register" && registered) && (
            <nav aria-label="Account options" className="auth-links">
              {mode === "login" && (
                <>
                  <Link href="/forgot-password">Forgot password?</Link>
                  <span>New to OpenKundi? <Link href="/register">Create an account</Link></span>
                </>
              )}
              {mode === "register" && (
                <span>Already have an account? <Link href="/login">Sign in</Link></span>
              )}
              {mode === "recovery" && (
                <span><Link href="/login">Return to sign in</Link></span>
              )}
            </nav>
          )}
        </section>
      </div>
    </main>
  );
}
