"use client";

import { type ReactNode, useMemo } from "react";
import { AuthProvider } from "@/hooks/useAuth";
import { WorkContextProvider } from "@/hooks/useWorkContext";
import {
  AppConfigContext,
  type AppConfig,
  useAppConfigLoader,
} from "@/hooks/useAppConfig";

function AppConfigBridge({ children }: { children: ReactNode }) {
  const { config, ready } = useAppConfigLoader();
  const value = useMemo<AppConfig>(
    () =>
      ready
        ? config
        : {
            marketplace_enabled: true,
            gateway_enabled: true,
            agent_management_v2: false,
            cyber_lab_agents: false,
          },
    [config, ready]
  );
  return (
    <AppConfigContext.Provider value={value}>{children}</AppConfigContext.Provider>
  );
}

export function Providers({ children }: { children: ReactNode }) {
  return (
    <AuthProvider>
      <WorkContextProvider>
        <AppConfigBridge>{children}</AppConfigBridge>
      </WorkContextProvider>
    </AuthProvider>
  );
}
