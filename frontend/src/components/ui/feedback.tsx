import type { ReactNode } from "react";

type FeedbackProps = {
  children: ReactNode;
  kind?: "info" | "success" | "error";
  role?: "status" | "alert" | "note";
};

export function Feedback({
  children,
  kind = "info",
  role = kind === "error" ? "alert" : "status",
}: FeedbackProps) {
  return (
    <div className={`feedback feedback--${kind}`} role={role}>
      {children}
    </div>
  );
}
