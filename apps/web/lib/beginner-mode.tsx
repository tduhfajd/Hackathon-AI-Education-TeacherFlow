"use client";

import * as React from "react";

const STORAGE_KEY = "teacherflow-beginner-mode";

type BeginnerModeContextValue = {
  enabled: boolean;
  setEnabled: (value: boolean) => void;
  toggle: () => void;
  hydrated: boolean;
};

const BeginnerModeContext = React.createContext<BeginnerModeContextValue | null>(
  null
);

export function BeginnerModeProvider({ children }: { children: React.ReactNode }) {
  const [enabled, setEnabledState] = React.useState(false);
  const [hydrated, setHydrated] = React.useState(false);

  React.useEffect(() => {
    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (raw === "1") setEnabledState(true);
    } catch {
      /* ignore */
    }
    setHydrated(true);
  }, []);

  const setEnabled = React.useCallback((value: boolean) => {
    setEnabledState(value);
    try {
      window.localStorage.setItem(STORAGE_KEY, value ? "1" : "0");
    } catch {
      /* ignore */
    }
  }, []);

  const toggle = React.useCallback(() => {
    setEnabled(!enabled);
  }, [enabled, setEnabled]);

  const value = React.useMemo(
    () => ({ enabled, setEnabled, toggle, hydrated }),
    [enabled, setEnabled, toggle, hydrated]
  );

  return (
    <BeginnerModeContext.Provider value={value}>
      {children}
    </BeginnerModeContext.Provider>
  );
}

export function useBeginnerMode(): BeginnerModeContextValue {
  const ctx = React.useContext(BeginnerModeContext);
  if (!ctx) {
    throw new Error("useBeginnerMode must be used within BeginnerModeProvider");
  }
  return ctx;
}

/** Help articles: force hints visible inside an interactive demo block. */
export function BeginnerModeDemoScope({ children }: { children: React.ReactNode }) {
  const base = useBeginnerMode();
  const value = React.useMemo(
    () => ({ ...base, enabled: true }),
    [base.enabled, base.setEnabled, base.toggle, base.hydrated]
  );
  return (
    <BeginnerModeContext.Provider value={value}>
      {children}
    </BeginnerModeContext.Provider>
  );
}
