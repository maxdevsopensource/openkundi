import Image from "next/image";

export function OpenKundiLoader({
  label = "Loading OpenKundi",
  fullScreen = false,
}: {
  label?: string;
  fullScreen?: boolean;
}) {
  return (
    <div
      aria-label={label}
      className={`openkundi-loader${fullScreen ? " openkundi-loader--full-screen" : ""}`}
      role="status"
    >
      <Image
        alt=""
        className="openkundi-loader__mark"
        height={42}
        src="/android-chrome-192x192.png"
        width={42}
      />
      <span aria-hidden="true" className="openkundi-loader__line" />
      <span className="openkundi-loader__label">{label}</span>
    </div>
  );
}
