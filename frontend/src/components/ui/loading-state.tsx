import { OpenKundiLoader } from "@/components/ui/openkundi-loader";

export function LoadingState({ label = "Loading" }: { label?: string }) {
  return <OpenKundiLoader label={label} />;
}
