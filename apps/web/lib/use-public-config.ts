"use client";

import * as React from "react";

import { config, type PublicConfig } from "@/lib/api-client";

const DEFAULT_CONFIG: PublicConfig = {
  subject_catalog_enabled: true,
  subjects_all_enabled: true,
  demo_subject_slugs: ["english", "math"],
};

export function usePublicConfig() {
  const [data, setData] = React.useState<PublicConfig>(DEFAULT_CONFIG);
  const [loading, setLoading] = React.useState(true);

  React.useEffect(() => {
    let cancelled = false;
    config
      .public()
      .then((cfg) => {
        if (!cancelled) setData(cfg);
      })
      .catch(() => {
        if (!cancelled) setData(DEFAULT_CONFIG);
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
