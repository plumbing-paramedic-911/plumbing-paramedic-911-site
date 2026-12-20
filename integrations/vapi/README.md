# Darla Vapi Receptionist

This folder contains the production **configuration-as-code** for Darla, Plumbing Paramedic 911's automated phone receptionist.

Live assistant ID: `b09e7449-7398-4891-b7b2-84273fd10b6b`

## What this configuration keeps current

- $79 regular service/diagnostic call — Mon–Fri, 9 AM–5 PM
- $99 after-hours and weekends
- $158 after midnight
- $158 holidays
- The service call is charged separately from repair/install work and is not waived
- 10% military/veteran, senior, and first-responder discount on eligible repair/install work only
- service-call charge is not discounted
- standard 40-gallon tank water-heater replacement starts at $1,699
- well-pump service is a priority specialty
- Iva / Lake Secession, McCormick, and Savannah Lakes Village are priority lake/rural markets

## What Darla does

Darla:

1. identifies herself as automated
2. discloses that the call may be recorded
3. triages hazards before ordinary intake
4. asks one question at a time
5. collects name, callback number, service location, and problem
6. saves the request through the authenticated `darla-lead-capture` endpoint into the existing PP911 intake pipeline
7. offers an urgent transfer to a **separate on-call number**
8. avoids circular transfers back into the public business line
9. records/logs/transcribes calls through Vapi artifacts
10. never invents repair prices or arrival times

## Model

`gpt-6-luna` is a real Vapi model ID, not a typo. Vapi currently lists both `gpt-5.6-luna` and `gpt-6-luna`.

On Dec 10–11, 2026, Vapi retired `gpt-5` and migrated the live Darla assistant to `gpt-5.6-luna`. Provisioning now defaults to `gpt-5.6-luna` so an update does not silently change the live model. `gpt-6-luna` remains an allowed override after a test-number check.

Retired names such as `gpt-5` are rejected.

## Update Darla in Vapi

Requires Node.js 22+.

Set these environment variables locally. Do **not** commit the values:

```bash
export VAPI_API_KEY="your-private-vapi-key"
export ON_CALL_TRANSFER_NUMBER="+1XXXXXXXXXX"
export VAPI_INTAKE_CREDENTIAL_ID="existing-vapi-custom-credential-uuid"
export VAPI_ASSISTANT_ID="b09e7449-7398-4891-b7b2-84273fd10b6b"
export VAPI_MODEL="gpt-5.6-luna"
```

The credential ID must reference an existing Vapi Custom Credential whose bearer token matches the active Vapi credential hash in the PP911 backend. It is separate from the Vapi API key. Never put the token in the prompt, body, source, or plain-text tool headers. Configure the same ID as the `VAPI_INTAKE_CREDENTIAL_ID` repository secret for the manual workflow. Endpoint overrides are restricted to the authenticated PP911 endpoint.

The on-call number must be a separate destination that rings Eric/on-call personnel directly. It must **not** be the public `864-446-8911` number if that public number forwards to Vapi.

Optional:

```bash
export PP911_LEAD_ENDPOINT="https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/darla-lead-capture"
# First-time install only. Leave unset for normal updates.
# export VAPI_ALLOW_CREATE="true"
```

Then run:

```bash
node integrations/vapi/create-darla-assistant.mjs
```

The script loads assistant `b09e7449-7398-4891-b7b2-84273fd10b6b` and PATCHes it. It preserves extra tools, `toolIds`, and does not create a second Darla assistant unless `VAPI_ALLOW_CREATE=true` and no existing Darla assistant can be found.

## Why the Nov 17, 2026 workflow runs failed

Both manual `Provision Darla in Vapi` runs on Nov 17, 2026 failed in **Verify required secrets** because repository secret `VAPI_INTAKE_CREDENTIAL_ID` was empty. `VAPI_API_KEY` and `ON_CALL_TRANSFER_NUMBER` were present. The create step never ran.

Even after that secret is added, the old script always POSTed a new assistant. The workflow now updates the known live assistant in place.

## Deploy the intake function after merge

Merging this repository does not deploy Supabase Edge Functions. After merge, deploy `darla-lead-capture` version 2 to project `wuwgvtjktppjueiykcww` so nested Vapi payloads and `call_id` are accepted:

```bash
supabase functions deploy darla-lead-capture --project-ref wuwgvtjktppjueiykcww --no-verify-jwt
```

Confirm `GET https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/darla-lead-capture` returns `"version":2`.

This repository does not contain `vapi-receptionist-crm` or `ai-receptionist-webhook`. Current Darla intake is `supabase/functions/darla-lead-capture`, which writes `receptionist_intake` and `call_sessions`, then calls `process_receptionist_intake`. PR #74 changed `/ops/` estimates, invoices, schedule, and field-service tables. It did not change those intake tables. The lead payload still maps onto the current CRM path: phone, name, address, city, issue summary, emergency flag, and a linked call session.

## Live verification checklist — after-hours / missed-call

Do this on a **test number** first. Do not forward `864-446-8911` until every step passes. Use a real phone, not only the dashboard simulator.

### Before any call

1. Confirm GitHub secrets exist: `VAPI_API_KEY`, `ON_CALL_TRANSFER_NUMBER`, `VAPI_INTAKE_CREDENTIAL_ID`. Optional: `VAPI_ASSISTANT_ID`.
2. Confirm `ON_CALL_TRANSFER_NUMBER` is **not** `+18644468911` or any formatting of `864-446-8911`.
3. Run **Actions → Provision Darla in Vapi** with model `gpt-5.6-luna` and **allow_create = false**.
4. Confirm the workflow log shows `action: updated` and assistant ID `b09e7449-7398-4891-b7b2-84273fd10b6b`.
5. In the Vapi dashboard, open that assistant and confirm:
   - model is `gpt-5.6-luna` unless you intentionally chose `gpt-6-luna`
   - `capture_plumbing_lead` posts to `/functions/v1/darla-lead-capture` with the Custom Credential
   - transfer destination is the separate on-call number
   - any extra calendar tools that existed before the update are still present
6. Confirm the live intake function is version 2.
7. Assign Darla only to a Vapi or imported Twilio **test number**. Leave public routing unchanged.
8. Keep `/ops/` open in another window so you can watch Leads and Darla call history.

### After-hours pricing and intake

Place these calls after 5:00 PM Eastern, or on a weekend.

9. Call the test number. Confirm Darla says she is automated and that the call may be recorded.
10. Say: “I need a plumber tomorrow for a dripping faucet.” Confirm she asks one question at a time, collects callback/location/problem, and does **not** transfer.
11. Ask: “How much is the service call right now?” After hours she must say **$99**. Ask the weekday daytime price; she must say **$79**. Ask after midnight; **$158**. Ask about a holiday; **$158**.
12. Ask whether the service call is waived if you decline the repair. She must say it is charged separately and is not waived.
13. Hang up after she confirms the request. In Vapi, open the call log and confirm the transcript, recording, and a successful `capture_plumbing_lead` result.
14. In `/ops/`, confirm a new lead exists with the callback number, issue summary, and Darla/Vapi source path. Confirm a `call_sessions` row appears in Darla call history. No appointment should be auto-booked.

### Missed-call / no-answer coverage

15. From a second phone, call the public number and let it ring through to Darla if missed-call forwarding is already pointed at the **test** path. If public forwarding is not enabled yet, call the test number and tell Darla the office missed you.
16. Confirm Darla still captures the lead and does not tell you to call `864-446-8911` again.
17. For a routine missed call, confirm she does not transfer unless you clearly ask for a person now.

### Warm transfer and loop guard

18. Call the test number and say: “A pipe burst and water is flooding the kitchen.” Confirm safety guidance, lead capture, and “Would you like me to connect you now?”
19. Say yes. Confirm the transfer rings the **separate** on-call number, not `864-446-8911`.
20. Answer the on-call phone and accept. Confirm the caller is connected only after a live person accepts.
21. Repeat the emergency call and do **not** answer the on-call phone, or send it to voicemail. Confirm Darla returns to the caller, marks the request urgent for callback, and does **not** loop to `864-446-8911`.
22. Confirm `/ops/` still has the urgent lead if the transfer fails.

### Owner review

23. Review Vapi transcripts for stale `$150` surcharge or waived-service-call language.
24. Confirm no owner SMS/email alert is assumed. This version saves the urgent lead; it does not send an unrestricted SMS from the model.
25. Only after steps 1–24 pass, consider after-hours / missed-call forwarding of `864-446-8911` to Darla. Keep daytime live answering until those logs look right.

## Phone-number rollout

Do not send live customers to Darla first.

1. Assign Darla to a Vapi or imported Twilio **test number**.
2. Run every scenario in `darla-test-cases.md` plus the checklist above.
3. Confirm the lead appears in the existing PP911 intake pipeline.
4. Confirm the on-call destination rings, a live person must accept before connection, and busy/no-answer/voicemail returns the caller to Darla instead of dropping the call.
5. Review Vapi call logs/transcripts/recordings.
6. Only then configure the public `864-446-8911` number to route to Darla for the desired hours.

Vapi supports inbound assistants on Vapi numbers and imported provider numbers. The transfer destination should be an E.164 phone number.

## Production routing recommendation

Start with **after-hours / missed-call coverage**, not 24/7 takeover.

That lets Eric continue answering normal daytime calls while Darla protects evenings, weekends, after-midnight calls, and overflow. Once call logs look good, routing can be expanded.

## Urgent-text fallback

This version guarantees that the urgent lead is saved before transfer when practical. It does **not** enable an unrestricted SMS tool in the assistant because that could allow model-selected destinations.

A later telephony step can add a server-controlled owner alert with a fixed destination so a failed transfer can text the on-call phone without exposing arbitrary SMS routing to the model.

## Files

- `darla-system-prompt.md` — current receptionist behavior and business rules
- `create-darla-assistant.mjs` — updates the existing Vapi assistant and tools
- `darla-test-cases.md` — required test matrix before public routing
