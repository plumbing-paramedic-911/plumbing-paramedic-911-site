import { readFile } from "node:fs/promises";

const DEFAULT_ASSISTANT_ID = "b09e7449-7398-4891-b7b2-84273fd10b6b";
const DEFAULT_ASSISTANT_NAME = "Darla - Plumbing Paramedic 911";
const DEFAULT_MODEL = "gpt-5.6-luna";
const ALLOWED_MODELS = new Set([
  "gpt-5.6-luna",
  "gpt-6-luna",
  "gpt-5.6-terra",
  "gpt-5.6-sol",
  "gpt-6.1-terra"
]);
const RETIRED_MODELS = new Set(["gpt-5", "gpt-5-mini", "gpt-5-nano", "gpt-5-pro"]);
const PUBLIC_NUMBER_DIGITS = "8644468911";
const LEAD_ENDPOINT_DEFAULT =
  "https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/darla-lead-capture";
const MANAGED_TOOL_NAMES = new Set(["capture_plumbing_lead"]);
const MANAGED_TOOL_TYPES = new Set(["transferCall", "endCall"]);

function log(event) {
  console.log(JSON.stringify(event));
}

function digitsOnly(value) {
  return String(value || "").replace(/\D/g, "");
}

function isPublicBusinessNumber(value) {
  const digits = digitsOnly(value);
  return digits === PUBLIC_NUMBER_DIGITS || digits === `1${PUBLIC_NUMBER_DIGITS}`;
}

function requireEnv(name) {
  const value = process.env[name];
  if (!value) throw new Error(`Missing required environment variable: ${name}`);
  return value;
}

function resolveModel(raw) {
  const model = (raw || DEFAULT_MODEL).trim();
  if (RETIRED_MODELS.has(model) || model === "gpt-5") {
    throw new Error(
      `VAPI_MODEL ${model} is retired. Use ${DEFAULT_MODEL} (live Darla after the Dec 2026 Vapi migration) or gpt-6-luna.`
    );
  }
  if (!ALLOWED_MODELS.has(model)) {
    throw new Error(
      `VAPI_MODEL ${model} is not in the supported Darla allowlist: ${[...ALLOWED_MODELS].join(", ")}`
    );
  }
  return model;
}

const required = ["VAPI_API_KEY", "ON_CALL_TRANSFER_NUMBER", "VAPI_INTAKE_CREDENTIAL_ID"];
for (const name of required) requireEnv(name);

const API_KEY = process.env.VAPI_API_KEY;
const ON_CALL = process.env.ON_CALL_TRANSFER_NUMBER;
const INTAKE_CREDENTIAL_ID = process.env.VAPI_INTAKE_CREDENTIAL_ID;
const LEAD_ENDPOINT = process.env.PP911_LEAD_ENDPOINT || LEAD_ENDPOINT_DEFAULT;
const ASSISTANT_ID = (process.env.VAPI_ASSISTANT_ID || DEFAULT_ASSISTANT_ID).trim();
const ALLOW_CREATE = process.env.VAPI_ALLOW_CREATE === "true";
const MODEL = resolveModel(process.env.VAPI_MODEL);

if (LEAD_ENDPOINT !== LEAD_ENDPOINT_DEFAULT) {
  throw new Error("PP911_LEAD_ENDPOINT must be the authenticated PP911 Darla endpoint");
}
if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(INTAKE_CREDENTIAL_ID)) {
  throw new Error("VAPI_INTAKE_CREDENTIAL_ID must identify an existing Vapi Custom Credential");
}
if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(ASSISTANT_ID)) {
  throw new Error("VAPI_ASSISTANT_ID must be the existing Darla assistant UUID");
}
if (!/^\+\d{8,15}$/.test(ON_CALL)) {
  throw new Error("ON_CALL_TRANSFER_NUMBER must be E.164 format, e.g. +18645551234");
}
if (isPublicBusinessNumber(ON_CALL) || ON_CALL === "+18644468911") {
  throw new Error(
    "ON_CALL_TRANSFER_NUMBER must be a separate on-call destination, not the public 864-446-8911 number. Using the public number can create a forwarding loop."
  );
}

const promptUrl = new URL("./darla-system-prompt.md", import.meta.url);
const systemPrompt = await readFile(promptUrl, "utf8");

const captureLeadTool = {
  type: "apiRequest",
  name: "capture_plumbing_lead",
  description:
    "Save a confirmed Plumbing Paramedic 911 caller request. Use after collecting a callback number and enough issue detail to identify the service. For urgent calls, save before transfer when practical.",
  method: "POST",
  url: LEAD_ENDPOINT,
  credentialId: INTAKE_CREDENTIAL_ID,
  timeoutSeconds: 10,
  body: {
    type: "object",
    properties: {
      name: {
        type: "string",
        description: "Caller's first and last name if provided. Do not invent a name."
      },
      phone: {
        type: "string",
        description: "Best callback number confirmed by the caller."
      },
      address: {
        type: "string",
        description: "Confirmed street address when provided; do not invent one."
      },
      city: {
        type: "string",
        description: "Service city if the caller provided it."
      },
      service: {
        type: "string",
        enum: [
          "Emergency Plumbing",
          "Well Pump",
          "Water Heater",
          "Drain / Sewer",
          "Leak / Water Line",
          "Fixture / Toilet",
          "Septic / Pump",
          "Commercial",
          "Other"
        ],
        description: "Best matching service category."
      },
      message: {
        type: "string",
        description:
          "Concise call summary including the plumbing problem, urgency, service location, safety facts, access notes, and preferred timing when known."
      },
      urgency: {
        type: "string",
        enum: ["emergency", "routine"],
        description: "Use emergency for active hazards or no-water well failures; otherwise routine."
      }
    },
    required: ["phone", "service", "message"],
    additionalProperties: false
  },
  parameters: [
    { key: "email", value: "" },
    { key: "website", value: "" },
    { key: "source_page", value: "vapi://darla-inbound" },
    { key: "form_id", value: "darla_vapi_receptionist" },
    { key: "call_id", value: "{{ call.id }}" },
    { key: "customer_number", value: "{{ customer.number }}" }
  ]
};

const transferTool = {
  type: "transferCall",
  destinations: [
    {
      type: "number",
      number: ON_CALL,
      description:
        "Plumbing Paramedic 911 on-call plumber. Use only for a true urgent plumbing need or when the caller specifically asks for a person now, after the caller clearly agrees to be transferred.",
      message: "I’m going to try the on-call plumber now. If they can’t take the call, I’ll come back on the line with you.",
      transferPlan: {
        mode: "warm-transfer-experimental",
        transferAssistant: {
          firstMessage:
            "Hi, this is Darla with Plumbing Paramedic 911. I have an urgent plumbing caller waiting. Can you take the call now?",
          firstMessageMode: "assistant-speaks-first",
          maxDurationSeconds: 45,
          silenceTimeoutSeconds: 15,
          model: {
            provider: "openai",
            model: MODEL,
            reasoningEffort: "none",
            serviceTier: "fast",
            messages: [
              {
                role: "system",
                content:
                  "You are the transfer assistant for Plumbing Paramedic 911. Use the prior caller conversation for concise context if the on-call plumber asks. Call transferSuccessful only after a live human explicitly confirms they will take the caller. Call transferCancel for voicemail, an IVR, an automated hold queue, silence/no usable response, or if the person declines. Do not connect the customer to voicemail or an automated system."
              }
            ]
          }
        },
        fallbackPlan: {
          message:
            "I wasn’t able to get the on-call plumber on the transfer. I’ve marked your request urgent for a callback, and I’m still here with you.",
          endCallEnabled: false
        }
      }
    }
  ]
};

function desiredAssistant() {
  return {
    name: DEFAULT_ASSISTANT_NAME,
    firstMessage:
      "Thanks for calling Plumbing Paramedic 911. This is Darla, the automated receptionist. This call may be recorded for service quality. Are you dealing with an active plumbing emergency, or do you need routine service?",
    firstMessageInterruptionsEnabled: true,
    model: {
      provider: "openai",
      model: MODEL,
      reasoningEffort: "none",
      serviceTier: "fast",
      messages: [{ role: "system", content: systemPrompt }],
      tools: [captureLeadTool, transferTool, { type: "endCall" }]
    },
    voice: {
      provider: "vapi",
      voiceId: "Clara",
      version: 2,
      language: "en"
    },
    artifactPlan: {
      recordingEnabled: true,
      loggingEnabled: true,
      transcriptPlan: {
        enabled: true,
        assistantName: "Darla",
        userName: "Caller"
      }
    },
    endCallMessage:
      "Thanks for calling Plumbing Paramedic 911. We’ll be in touch. Goodbye."
  };
}

function isManagedTool(tool) {
  if (!tool || typeof tool !== "object") return false;
  if (MANAGED_TOOL_TYPES.has(tool.type)) return true;
  if (MANAGED_TOOL_NAMES.has(tool.name)) return true;
  return false;
}

const PRESERVED_MODEL_FIELDS = [
  "temperature",
  "maxTokens",
  "toolRefs",
  "fallbackModels",
  "promptCacheKey",
  "promptCacheRetention",
  "knowledgeBase",
  "knowledgeBaseId",
  "emotionRecognitionEnabled"
];

function mergeAssistant(existing) {
  const desired = desiredAssistant();
  const existingModel = existing?.model && typeof existing.model === "object" ? existing.model : {};
  const preservedModel = {};
  for (const key of PRESERVED_MODEL_FIELDS) {
    if (existingModel[key] !== undefined) preservedModel[key] = existingModel[key];
  }
  const existingTools = Array.isArray(existingModel.tools) ? existingModel.tools : [];
  const preservedTools = existingTools.filter(tool => !isManagedTool(tool));
  const existingToolIds = Array.isArray(existingModel.toolIds) ? existingModel.toolIds : [];
  return {
    ...desired,
    model: {
      ...preservedModel,
      ...desired.model,
      tools: [...desired.model.tools, ...preservedTools],
      ...(existingToolIds.length ? { toolIds: existingToolIds } : {})
    }
  };
}

async function vapi(path, { method = "GET", body } = {}) {
  const response = await fetch(`https://api.vapi.ai${path}`, {
    method,
    headers: {
      Authorization: `Bearer ${API_KEY}`,
      "Content-Type": "application/json"
    },
    ...(body ? { body: JSON.stringify(body) } : {})
  });
  const text = await response.text();
  let json = null;
  try { json = text ? JSON.parse(text) : null; } catch { json = { raw: text }; }
  return { ok: response.ok, status: response.status, json, text };
}

async function findAssistantByName() {
  const listed = await vapi("/assistant");
  if (!listed.ok) {
    throw new Error(`Unable to list Vapi assistants (${listed.status}): ${listed.text}`);
  }
  const rows = Array.isArray(listed.json) ? listed.json : listed.json?.results || [];
  return rows.filter(row => row && row.name === DEFAULT_ASSISTANT_NAME);
}

log({
  step: "start",
  assistantId: ASSISTANT_ID,
  model: MODEL,
  allowCreate: ALLOW_CREATE,
  leadEndpoint: LEAD_ENDPOINT
});

let existing = null;
const fetched = await vapi(`/assistant/${ASSISTANT_ID}`);
if (fetched.ok) {
  existing = fetched.json;
  log({ step: "found", assistantId: existing.id, name: existing.name, currentModel: existing.model?.model });
} else if (fetched.status === 404) {
  log({ step: "missing-id", assistantId: ASSISTANT_ID, status: 404 });
  const named = await findAssistantByName();
  if (named.length > 1) {
    throw new Error(
      `Found ${named.length} assistants named "${DEFAULT_ASSISTANT_NAME}". Refusing to create a duplicate. Set VAPI_ASSISTANT_ID to the live assistant.`
    );
  }
  if (named.length === 1) {
    existing = named[0];
    log({ step: "found-by-name", assistantId: existing.id, name: existing.name });
  }
} else {
  throw new Error(`Unable to load Darla assistant ${ASSISTANT_ID} (${fetched.status}): ${fetched.text}`);
}

let saved;
let action;
if (existing?.id) {
  const payload = mergeAssistant(existing);
  const transferNumbers = payload.model.tools
    .filter(tool => tool.type === "transferCall")
    .flatMap(tool => (tool.destinations || []).map(destination => destination.number));
  if (transferNumbers.some(isPublicBusinessNumber)) {
    throw new Error("Refusing to save a transfer destination that loops back to +18644468911");
  }
  log({
    step: "update",
    assistantId: existing.id,
    preservedTools: payload.model.tools.filter(tool => !isManagedTool(tool)).map(tool => tool.name || tool.type),
    preservedToolIds: payload.model.toolIds || []
  });
  const patched = await vapi(`/assistant/${existing.id}`, { method: "PATCH", body: payload });
  if (!patched.ok) {
    throw new Error(`Darla assistant update failed (${patched.status}): ${patched.text}`);
  }
  saved = patched.json;
  action = "updated";
} else if (ALLOW_CREATE) {
  log({ step: "create", reason: "no existing Darla assistant found and VAPI_ALLOW_CREATE=true" });
  const created = await vapi("/assistant", { method: "POST", body: desiredAssistant() });
  if (!created.ok) {
    throw new Error(`Darla assistant creation failed (${created.status}): ${created.text}`);
  }
  saved = created.json;
  action = "created";
} else {
  throw new Error(
    `Darla assistant ${ASSISTANT_ID} was not found. Refusing to create a duplicate. Restore that assistant or set VAPI_ALLOW_CREATE=true only for a first-time install.`
  );
}

log({
  ok: true,
  action,
  assistantId: saved.id,
  name: saved.name,
  model: saved.model?.model || MODEL,
  next: "Keep Darla on a TEST number until the after-hours / missed-call checklist in integrations/vapi/README.md passes. Do not forward 864-446-8911 until then."
});
