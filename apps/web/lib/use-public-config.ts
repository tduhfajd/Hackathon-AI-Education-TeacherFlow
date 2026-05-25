"use client";

import * as React from "react";

import { config } from "@/lib/api-client";
import { FAIL_CLOSED_PUBLIC_CONFIG } from "@/lib/public-config-default";

export function usePublicConfig() {
  const [data, setData] = React.useState(FAIL_CLOSED_PUBLIC_CONFIG);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    let cancelled = false;
    config
      .public()
      .then((cfg) => {
        if (!cancelled) setData(cfg);
      })
      .catch(() => {
        if (!cancelled) setData(FAIL_CLOSED_PUBLIC_CONFIG);
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return { config: data, loading };
}
