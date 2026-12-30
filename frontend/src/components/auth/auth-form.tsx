"use client";

import Link from "next/link";
import Image from "next/image";
import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { apiRequest, ApiError } from "@/lib/api";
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
    description: "Set up your OpenKundi account to get started.",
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
  const pageCopy = copy[mode];

  async function handleContinue() {
    setMessage("");
    setError("");
    if (!formRef.current?.reportValidity()) {
      return;
    }

    if (mode === "register") {
      setMessage("Account creation is not available in this frontend yet. No account was created.");
      return;
    }

    const formData = new FormData(formRef.current);
    setSubmitting(true);
    try {
      if (mode === "login") {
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
    <section aria-labelledby="auth-heading" className="auth-card card">
      <div className="auth-card__heading">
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
        <h1 id="auth-heading">{pageCopy.title}</h1>
        <p>{pageCopy.description}</p>
      </div>
      {mode !== "login" && (
        <Feedback role="note">
          {mode === "register"
            ? "Account creation is not available here yet. Your information will not be sent."
            : "Password recovery sends an account-safe request; the service will not reveal whether an email is registered."}
        </Feedback>
      )}
      {mode === "register" && (
        <Feedback role="note">
          Email verification and applicable OpenKundi and organization policy acceptance are required before workspace access. These steps are not connected or recorded in this preview.
        </Feedback>
      )}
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
            required
            type="password"
          />
        )}
        <Button className="auth-form__submit" disabled={submitting} type="submit">
          {submitting ? "Please wait…" : pageCopy.action}
        </Button>
      </form>
      {message && <Feedback kind="success">{message}</Feedback>}
      {error && <Feedback kind="error">{error}</Feedback>}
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
    </section>
  );
}
