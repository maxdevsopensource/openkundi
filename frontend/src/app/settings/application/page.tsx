import type { Metadata } from "next";
import { ApplicationSettings } from "@/components/settings/application-settings";

export const metadata: Metadata = { title: "Application Settings" };

export default function ApplicationSettingsPage() {
  return <ApplicationSettings />;
}
