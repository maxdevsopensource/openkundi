"use client";

import { useEffect, useRef } from "react";
import type { KeyboardEvent as ReactKeyboardEvent, ReactNode } from "react";

export function DismissiblePopover({ children }: { children: ReactNode }) {
  const popoverRef = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    function closeWhenOutside(event: Event) {
      const popover = popoverRef.current;
      const target = event.target;

      if (
        !popover?.open ||
        !(target instanceof Node) ||
        popover.contains(target)
      ) {
        return;
      }

      popover.open = false;
    }

    document.addEventListener("pointerdown", closeWhenOutside);
    document.addEventListener("focusin", closeWhenOutside);

    return () => {
      document.removeEventListener("pointerdown", closeWhenOutside);
      document.removeEventListener("focusin", closeWhenOutside);
    };
  }, []);

  function handleKeyDown(event: ReactKeyboardEvent<HTMLDetailsElement>) {
    const popover = popoverRef.current;
    if (event.key !== "Escape" || !popover?.open) return;

    event.preventDefault();
    popover.open = false;
    popover.querySelector("summary")?.focus();
  }

  return (
    <details className="popover" onKeyDown={handleKeyDown} ref={popoverRef}>
      {children}
    </details>
  );
}
