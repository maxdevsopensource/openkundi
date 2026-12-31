"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, apiRequest } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";

export function DevDashboardAccess() {
  const router = useRouter();
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");

  async function openWorkspace() {
    setSubmitting(true);
    setError("");
    try {
      await apiRequest("/auth/development/bootstrap", { method: "POST" });
      router.push("/organizations");
      router.refresh();
    } catch (caught) {
      setError(caught instanceof ApiError
        ? caught.message
        : "Local development access could not be started.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="auth-form">
      <Feedback role="note">
        Local development only. This creates or reuses a clearly labeled synthetic developer account and CBO workspace.
      </Feedback>
      <Button
        className="auth-form__submit"
        disabled={submitting}
        onClick={() => void openWorkspace()}
        type="button"
        variant="secondary"
      >
        {submitting ? "Opening development workspace…" : "Open local development workspace"}
      </Button>
      {error && <Feedback kind="error">{error}</Feedback>}
    </div>
  );
}
