const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const root = path.resolve(__dirname, "..");
const prompt = fs.readFileSync(path.join(root, "integrations/vapi/darla-system-prompt.md"), "utf8");
const script = fs.readFileSync(path.join(root, "integrations/vapi/create-darla-assistant.mjs"), "utf8");
const LIVE_ASSISTANT_ID = "b09e7449-7398-4891-b7b2-84273fd10b6b";

test("Darla carries the current PP911 service-call policy", () => {
  assert.match(prompt, /\$79[^\n]*Monday through Friday[^\n]*9:00 AM.?5:00 PM/i);
  assert.match(prompt, /\$99[^\n]*after-hours and weekends/i);
  assert.match(prompt, /\$158[^\n]*after midnight/i);
  assert.match(prompt, /\$158[^\n]*holiday/i);
  assert.match(prompt, /charged even if the caller declines the repair/i);
  assert.match(prompt, /Never say the service call is free, waived/i);
});

test("Darla keeps the service call outside percentage discounts", () => {
  assert.match(prompt, /10% off eligible repair\/install work/i);
  assert.match(prompt, /does \*\*not\*\* reduce the \$79 \/ \$99 \/ \$158 service-call charge/i);
  assert.match(prompt, /discounts do not stack/i);
});

test("Darla does not restore retired pricing language", () => {
  const lower = prompt.toLowerCase();
  for (const stale of [
    "$150 after-hours surcharge",
    "service call fee is waived",
    "free diagnostic",
    "free on-site estimates"
  ]) {
    assert.ok(!lower.includes(stale), `Darla prompt must not contain retired wording: ${stale}`);
  }
});

test("Darla never routes the forwarded public line back into itself", () => {
  assert.match(script, /ON_CALL_TRANSFER_NUMBER/);
  assert.match(script, /8644468911/);
  assert.match(script, /create a forwarding loop/i);
  assert.match(prompt, /must never point back to the public business number/i);
});

test("Darla uses recoverable assistant-based warm transfer", () => {
  assert.match(script, /mode: "warm-transfer-experimental"/);
  assert.doesNotMatch(script, /mode: "blind-transfer"/);
  assert.match(script, /transferAssistant/);
  assert.match(script, /transferSuccessful/);
  assert.match(script, /transferCancel/);
  assert.match(script, /fallbackPlan/);
  assert.match(script, /endCallEnabled: false/);
  assert.match(script, /voicemail|IVR/i);
});

test("Darla captures leads before emergency transfer when practical", () => {
  assert.match(script, /type: "apiRequest"/);
  assert.match(script, /name: "capture_plumbing_lead"/);
  assert.match(script, /darla-lead-capture/);
  assert.match(script, /type: "transferCall"/);
  assert.match(prompt, /save the lead \*\*before transfer when practical\*\*/i);
});

test("Darla uses a supported Vapi model and a female Vapi voice", () => {
  assert.match(script, /gpt-5\.6-luna/);
  assert.match(script, /gpt-6-luna/);
  assert.match(script, /RETIRED_MODELS/);
  assert.doesNotMatch(script, /DEFAULT_MODEL = "gpt-5"/);
  assert.match(script, /voiceId: "Clara"/);
  assert.match(script, /version: 2/);
  assert.match(script, /serviceTier: "fast"/);
});

test("Darla discloses automation and recording", () => {
  assert.match(script, /automated receptionist/i);
  assert.match(script, /call may be recorded/i);
  assert.match(script, /recordingEnabled: true/);
  assert.match(script, /transcriptPlan/);
});

test("provisioning updates the known live assistant instead of always creating", () => {
  assert.match(script, new RegExp(LIVE_ASSISTANT_ID));
  assert.match(script, /method: "PATCH"/);
  assert.match(script, /VAPI_ALLOW_CREATE/);
  assert.match(script, /Refusing to create a duplicate/);
});

async function runProvision(overrides = {}, handlers = {}) {
  const env = {
    VAPI_API_KEY: "test-private-key",
    ON_CALL_TRANSFER_NUMBER: "+18649408453",
    VAPI_INTAKE_CREDENTIAL_ID: "11111111-2222-4333-8444-555555555555",
    ...overrides
  };
  const requests = [];
  const logs = [];
  const existing = handlers.existing === undefined ? {
    id: LIVE_ASSISTANT_ID,
    name: "Darla - Plumbing Paramedic 911",
    model: {
      model: "gpt-5.6-luna",
      tools: [
        { type: "apiRequest", name: "capture_plumbing_lead" },
        { type: "transferCall", destinations: [{ number: "+18649408453" }] },
        { type: "endCall" },
        { type: "apiRequest", name: "lookup_calendar_slot" }
      ],
      toolIds: ["aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"],
      temperature: 0.2,
      maxTokens: 400,
      toolRefs: [{ toolId: "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee", version: "v1" }]
    }
  } : handlers.existing;
  const run = new (Object.getPrototypeOf(async function () {}).constructor)(
    "process", "fetch", "console", "readFile", "moduleUrl",
    script.replace('import { readFile } from "node:fs/promises";', "").replaceAll("import.meta.url", "moduleUrl")
  );
  await run({ env }, async (url, options = {}) => {
    const method = options.method || "GET";
    const body = options.body ? JSON.parse(options.body) : null;
    requests.push({ url, method, options, body });
    if (handlers.fetch) return handlers.fetch({ url, method, body, existing });
    if (method === "GET" && String(url).endsWith(`/assistant/${LIVE_ASSISTANT_ID}`)) {
      if (!existing) return { ok: false, status: 404, text: async () => "not found", json: async () => ({}) };
      return { ok: true, status: 200, json: async () => existing, text: async () => JSON.stringify(existing) };
    }
    if (method === "GET" && String(url).endsWith("/assistant")) {
      const rows = handlers.listed || [];
      return { ok: true, status: 200, json: async () => rows, text: async () => JSON.stringify(rows) };
    }
    if (method === "PATCH" || method === "POST") {
      const saved = { id: existing?.id || "created-assistant", name: "Darla - Plumbing Paramedic 911", model: body.model };
      return { ok: true, status: 200, json: async () => saved, text: async () => JSON.stringify(saved) };
    }
    return { ok: false, status: 500, text: async () => "unexpected", json: async () => ({}) };
  }, { log: value => logs.push(value) }, async () => prompt,
  pathToFileURL(path.join(root, "integrations/vapi/create-darla-assistant.mjs")).href);
  return { requests, logs };
}

test("provisioned intake authenticates with a stored credential on the dedicated endpoint", async () => {
  const { requests, logs } = await runProvision();
  const patch = requests.find(request => request.method === "PATCH");
  assert.ok(patch, "existing Darla assistant should be updated in place");
  assert.equal(requests.some(request => request.method === "POST"), false);
  const tool = patch.body.model.tools.find(tool => tool.name === "capture_plumbing_lead");
  assert.equal(tool.url, "https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/darla-lead-capture");
  assert.equal(tool.credentialId, "11111111-2222-4333-8444-555555555555");
  assert.equal(tool.method, "POST");
  assert.equal(tool.body.additionalProperties, false);
  assert.ok(tool.body.properties.address);
  assert.ok(tool.body.properties.urgency);
  assert.ok(tool.parameters.some(parameter => parameter.key === "call_id" && parameter.value === "{{ call.id }}"));
  assert.ok(!JSON.stringify(tool).includes("test-private-key"));
  assert.ok(!JSON.stringify(logs).includes("test-private-key"));
  assert.equal(tool.headers?.Authorization, undefined);
  assert.equal(patch.body.model.model, "gpt-5.6-luna");
  assert.ok(patch.body.model.tools.some(item => item.name === "lookup_calendar_slot"));
  assert.deepEqual(patch.body.model.toolIds, ["aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee"]);
  assert.equal(patch.body.model.temperature, 0.2);
  assert.equal(patch.body.model.maxTokens, 400);
  assert.deepEqual(patch.body.model.toolRefs, [{ toolId: "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee", version: "v1" }]);
  const transfer = patch.body.model.tools.find(item => item.type === "transferCall");
  assert.equal(transfer.destinations[0].number, "+18649408453");
});

test("provisioning rejects missing intake authentication and untrusted endpoints before network access", async () => {
  await assert.rejects(runProvision({ VAPI_INTAKE_CREDENTIAL_ID: "" }), /Missing required environment variable/);
  await assert.rejects(runProvision({ VAPI_INTAKE_CREDENTIAL_ID: "invalid" }), /existing Vapi Custom Credential/);
  await assert.rejects(runProvision({ PP911_LEAD_ENDPOINT: "https://example.com/collect" }), /authenticated PP911 Darla endpoint/);
  await assert.rejects(runProvision({ ON_CALL_TRANSFER_NUMBER: "+18644468911" }), /forwarding loop/);
  await assert.rejects(runProvision({ ON_CALL_TRANSFER_NUMBER: "+1 864-446-8911" }), /E.164|forwarding loop/);
  await assert.rejects(runProvision({ VAPI_MODEL: "gpt-5" }), /retired/);
  await assert.rejects(runProvision({ VAPI_MODEL: "gpt-6-luna-typo" }), /allowlist/);
});

test("provisioning refuses to create a duplicate when the live assistant is missing", async () => {
  await assert.rejects(
    runProvision({}, { existing: null, listed: [] }),
    /Refusing to create a duplicate/
  );
});

test("provisioning can create only when explicitly allowed", async () => {
  const { requests, logs } = await runProvision(
    { VAPI_ALLOW_CREATE: "true" },
    { existing: null, listed: [] }
  );
  assert.equal(requests.some(request => request.method === "POST" && String(request.url).endsWith("/assistant")), true);
  assert.match(logs.join("\n"), /"action":"created"/);
});

test("manual workflow updates the known assistant and requires the intake credential", () => {
  const workflow = fs.readFileSync(path.join(root, ".github/workflows/provision-darla.yml"), "utf8");
  assert.match(workflow, /functions\/v1\/darla-lead-capture/);
  assert.doesNotMatch(workflow, /website-lead-capture/);
  assert.equal((workflow.match(/VAPI_INTAKE_CREDENTIAL_ID: \$\{\{ secrets\.VAPI_INTAKE_CREDENTIAL_ID \}\}/g) || []).length, 2);
  assert.match(workflow, /b09e7449-7398-4891-b7b2-84273fd10b6b/);
  assert.match(workflow, /gpt-5\.6-luna/);
  assert.match(workflow, /allow_create/);
  assert.match(workflow, /test_darla_lead_capture\.cjs/);
});
