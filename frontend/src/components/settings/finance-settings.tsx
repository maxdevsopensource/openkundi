"use client";

import { useCallback, useEffect, useState, type FormEvent } from "react";
import { SettingsCard } from "@/components/settings/settings-card";
import { Button } from "@/components/ui/button";
import { Feedback } from "@/components/ui/feedback";
import { OpenKundiLoader } from "@/components/ui/openkundi-loader";
import { StatusBadge } from "@/components/ui/status-badge";
import { apiData } from "@/lib/api";

type FinanceSettingsData = {
  accounting_basis: "cash" | "accrual";
  functional_currency: string;
  updated_at?: string;
};

type FeedbackState = { kind: "success" | "error"; text: string };

export function FinanceSettings({
  currencyCode,
  organizationId,
  permissions,
}: {
  currencyCode: string;
  organizationId: string;
  permissions: ReadonlySet<string>;
}) {
  const canRead = permissions.has("finance:read");
  const canConfigure = permissions.has("finance:configure");
  const [settings, setSettings] = useState<FinanceSettingsData | null>(null);
  const [basis, setBasis] = useState("");
  const [loading, setLoading] = useState(false);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<FeedbackState | null>(null);

  const refresh = useCallback(async () => {
    if (!canRead) return;
    setLoading(true);
    setFeedback(null);
    try {
      const response = await apiData<FinanceSettingsData | null>(
        `/organizations/${organizationId}/finance/settings`,
      );
      setSettings(response.data);
      setBasis(response.data?.accounting_basis ?? "");
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Financial settings could not be loaded.",
      });
    } finally {
      setLoading(false);
    }
  }, [canRead, organizationId]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setFeedback(null);
    try {
      const response = await apiData<FinanceSettingsData>(
        `/organizations/${organizationId}/finance/settings`,
        {
          method: "PUT",
          body: JSON.stringify({ accounting_basis: basis }),
        },
      );
      setSettings(response.data);
      setFeedback({ kind: "success", text: "Accounting basis was saved by the organization finance API." });
    } catch (caught) {
      setFeedback({
        kind: "error",
        text: caught instanceof Error ? caught.message : "Accounting basis could not be saved.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <SettingsCard
      description="The existing finance settings API exposes accounting basis and the organization's functional currency."
      title="Financial configuration"
    >
      {!canRead ? (
        <Feedback role="note">
          The finance settings endpoints require <code>finance:read</code>. This proposed permission is not in the active RBAC catalog, so no financial settings were requested.
        </Feedback>
      ) : loading ? (
        <OpenKundiLoader label="Loading financial configuration" />
      ) : (
        <>
          {feedback && <Feedback kind={feedback.kind}>{feedback.text}</Feedback>}
          <dl className="settings-definition-list">
            <div><dt>Functional currency</dt><dd>{settings?.functional_currency ?? currencyCode}</dd></div>
            <div>
              <dt>Accounting basis</dt>
              <dd>{settings?.accounting_basis ?? "Not configured"}</dd>
            </div>
          </dl>
          {canConfigure ? (
            <form className="settings-form settings-finance-form" onSubmit={(event) => void submit(event)}>
              <div className="field">
                <label className="field__label" htmlFor="settings-accounting-basis">Accounting basis</label>
                <select
                  className="field__input"
                  id="settings-accounting-basis"
                  onChange={(event) => setBasis(event.currentTarget.value)}
                  required
                  value={basis}
                >
                  <option value="">Choose an accounting basis</option>
                  <option value="cash">Cash</option>
                  <option value="accrual">Accrual</option>
                </select>
              </div>
              <Feedback role="note">
                The backend rejects changes after the first journal entry. Functional currency changes are not supported by this endpoint.
              </Feedback>
              <label className="settings-confirm">
                <input required type="checkbox" />
                <span>I confirm this accounting-basis choice for the active organization.</span>
              </label>
              <Button disabled={busy || !basis} type="submit">
                {busy ? "Saving configuration…" : "Save accounting basis"}
              </Button>
            </form>
          ) : (
            <Feedback role="note">
              Changes require the organization-scoped <code>finance:configure</code> permission.
            </Feedback>
          )}
          <StatusBadge tone={canConfigure ? "success" : "warning"}>
            {canConfigure ? "Configuration access available" : "Read only"}
          </StatusBadge>
        </>
      )}
    </SettingsCard>
  );
}
