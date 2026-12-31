"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/button";
import { Icon } from "@/components/ui/icon";

const themeStorageKey = "openkundi.theme";

export function ThemeToggle() {
  const [isDark, setIsDark] = useState(false);

  useEffect(() => {
    function syncTheme() {
      const savedTheme = window.localStorage.getItem(themeStorageKey);
      const dark = savedTheme === "dark";
      document.documentElement.dataset.theme = dark ? "dark" : "light";
      setIsDark(dark);
    }

    syncTheme();
    window.addEventListener("openkundi:theme-change", syncTheme);
    window.addEventListener("storage", syncTheme);
    return () => {
      window.removeEventListener("openkundi:theme-change", syncTheme);
      window.removeEventListener("storage", syncTheme);
    };
  }, []);

  function toggleTheme() {
    const nextIsDark = !isDark;
    document.documentElement.dataset.theme = nextIsDark ? "dark" : "light";
    window.localStorage.setItem(themeStorageKey, nextIsDark ? "dark" : "light");
    setIsDark(nextIsDark);
    window.dispatchEvent(new Event("openkundi:theme-change"));
  }

  return (
    <Button
      aria-label={`Switch to ${isDark ? "light" : "dark"} theme`}
      className="icon-button"
      onClick={toggleTheme}
      type="button"
      variant="ghost"
    >
      <Icon name={isDark ? "sun" : "moon"} />
    </Button>
  );
}
