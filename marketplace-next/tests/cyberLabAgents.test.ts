import assert from "node:assert/strict";
import { test } from "node:test";

import {
  CYBER_LAB_TRACK_RECORD,
  cyberLabAgentIds,
  visibleAgents,
} from "../lib/cyberLabAgents.ts";

test("track record slots stay unreported", () => {
  assert.equal(CYBER_LAB_TRACK_RECORD.length, 3);
  for (const row of CYBER_LAB_TRACK_RECORD) {
    assert.equal(row.value, "Not yet reported");
    assert.equal(/\d/.test(row.value), false);
  }
  assert.deepEqual(
    CYBER_LAB_TRACK_RECORD.map((row) => row.label),
    ["Completed jobs", "Determination rate", "Accuracy confirmed over time"]
  );
});

test("an empty allowlist hides nothing", () => {
  const agents = [{ id: "bot-other" }];
  assert.deepEqual(
    visibleAgents(agents, { enabled: false, ids: cyberLabAgentIds("") }),
    agents
  );
});

test("flag off drops allowlisted agents and flag on keeps them", () => {
  const agents = [{ id: "bot-lab" }, { id: "bot-other" }];
  const ids = cyberLabAgentIds(" bot-lab , ,bot-other-language ");
  assert.deepEqual(
    visibleAgents(agents, { enabled: false, ids }).map((agent) => agent.id),
    ["bot-other"]
  );
  assert.deepEqual(
    visibleAgents(agents, { enabled: true, ids }).map((agent) => agent.id),
    ["bot-lab", "bot-other"]
  );
});
