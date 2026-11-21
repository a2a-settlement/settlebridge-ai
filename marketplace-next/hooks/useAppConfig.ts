import { createContext, useContext, useEffect, useState } from "react";
import api from "@/services/api";

export interface AppConfig {
  marketplace_enabled: boolean;
  gateway_enabled: boolean;
  agent_management_v2: boolean;
  cyber_lab_agents: boolean;
}

const defaults: AppConfig = {
  marketplace_enabled: false,
  gateway_enabled: true,
  agent_management_v2: false,
  cyber_lab_agents: false,
};

const AppConfigContext = createContext<AppConfig>(defaults);

export function useAppConfig() {
  return useContext(AppConfigContext);
}

export { AppConfigContext };

export function useAppConfigLoader() {
  const [config, setConfig] = useState<AppConfig>(defaults);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    api
      .get<AppConfig>("/config")
      .then(({ data }) =>
        setConfig({
          marketplace_enabled: Boolean(data.marketplace_enabled),
          gateway_enabled: Boolean(data.gateway_enabled),
          agent_management_v2: Boolean(data.agent_management_v2),
          cyber_lab_agents: Boolean(data.cyber_lab_agents),
        })
      )
      .catch(() => {})
      .finally(() => setReady(true));
  }, []);

  return { config, ready };
}
