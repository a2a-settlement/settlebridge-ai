export const CYBER_LAB_TRACK_RECORD = [
  { label: "Completed jobs", value: "Not yet reported" },
  { label: "Determination rate", value: "Not yet reported" },
  { label: "Accuracy confirmed over time", value: "Not yet reported" },
] as const;

export function cyberLabAgentIds(raw: string | undefined): Set<string> {
  return new Set(
    (raw ?? "")
      .split(",")
      .map((part) => part.trim())
      .filter((part) => part.length > 0)
  );
}

export function visibleAgents<T extends { id: string }>(
  agents: readonly T[],
  options: { enabled: boolean; ids: ReadonlySet<string> }
): T[] {
  if (options.enabled) return [...agents];
  return agents.filter((agent) => !options.ids.has(agent.id));
}
