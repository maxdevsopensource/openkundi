import type { Metadata } from "next";
import { PublicLanding } from "@/components/landing/public-landing";

export const metadata: Metadata = {
  title: "OpenKundi | Community organization management",
  description:
    "OpenKundi helps community organizations manage members, governance and financial accountability.",
};

export default function HomePage() {
  const appUrl = process.env.NEXT_PUBLIC_APP_URL?.trim() || "/organizations";
  return <PublicLanding appUrl={appUrl} />;
}
