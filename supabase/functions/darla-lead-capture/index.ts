// Darla lead capture, version 3.
// Accepts the current Vapi apiRequest body and nested Vapi server/tool envelopes.
// Writes receptionist_intake + call_sessions, then process_receptionist_intake.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import {createClient} from "npm:@supabase/supabase-js@2.57.4";
const reply=(v:unknown,status=200)=>Response.json(v,{status});
const clean=(v:unknown,n=200)=>typeof v==="string"?v.trim().slice(0,n):"";
const phoneText=(v:unknown)=>typeof v==="number"&&Number.isFinite(v)?String(Math.trunc(v)):clean(v,40);
const hash=async(v:string)=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(v)))).map(x=>x.toString(16).padStart(2,"0")).join("");
const usDigits=(v:unknown)=>{let digits=phoneText(v).replace(/\D/g,"");if(digits.length===11&&digits[0]==="1")digits=digits.slice(1);return digits.length===10?digits:"";};

function asObject(value:unknown):Record<string,unknown>{
 if(!value)return {};
 if(typeof value==="string"){
  try{const parsed=JSON.parse(value);return parsed&&typeof parsed==="object"&&!Array.isArray(parsed)?parsed as Record<string,unknown>:{};}catch{return {};}
 }
 return typeof value==="object"&&!Array.isArray(value)?value as Record<string,unknown>:{};
}

function firstToolArgs(message:Record<string,unknown>){
 const lists=[message.toolCallList,message.toolCalls,message.toolWithToolCallList];
 for(const list of lists){
  if(!Array.isArray(list)||!list.length)continue;
  const tool=asObject(list[0]);
  const nested=asObject(tool.function);
  const raw=nested.arguments??tool.arguments??tool.parameters??tool.function;
  const args=asObject(raw);
  if(Object.keys(args).length)return args;
 }
 return {};
}

function unwrapPayload(raw:unknown){
 const root=asObject(raw);
 const message=asObject(root.message);
 const call=asObject(message.call??root.call);
 const customer=asObject(call.customer??message.customer??root.customer);
 const toolArgs=firstToolArgs(message);
 const nestedArgs=asObject(root.arguments);
 const flat=Object.keys(toolArgs).length?toolArgs:Object.keys(nestedArgs).length?nestedArgs:root;
 const callId=clean(flat.call_id||root.call_id||message.callId||call.id,80);
 const customerNumber=phoneText(flat.customer_number)||phoneText(customer.number)||phoneText(root.customer_number);
 return {
  name:flat.name??root.name,
  phone:phoneText(flat.phone)||phoneText(root.phone),
  address:flat.address??flat.address_line1??root.address??root.address_line1,
  city:flat.city??root.city,
  service:flat.service??root.service,
  message:flat.message??flat.issue??root.message??root.issue,
  urgency:flat.urgency??root.urgency,
  email:flat.email??root.email,
  source_page:flat.source_page??root.source_page,
  form_id:flat.form_id??root.form_id,
  call_id:callId,
  customer_number:customerNumber
 };
}

Deno.serve(async(req:Request)=>{
 if(req.method==="GET")return reply({ok:true,service:"darla-lead-capture",version:3});
 if(req.method!=="POST")return reply({ok:false,error:"Method not allowed"},405);
 const token=(req.headers.get("authorization")||"").replace(/^Bearer\s+/i,"").trim();
 if(!token)return reply({ok:false,error:"Unauthorized"},401);
 const key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")||JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")||"{}").default;
 if(!key)return reply({ok:false,error:"Service unavailable"},503);
 const sb=createClient(Deno.env.get("SUPABASE_URL")!,key,{auth:{persistSession:false,autoRefreshToken:false}});
 const {data:credential,error:authError}=await sb.from("integration_credentials").select("id").eq("provider","vapi").eq("token_hash",await hash(token)).eq("active",true).maybeSingle();
 if(authError||!credential)return reply({ok:false,error:"Unauthorized"},401);
 try{
 const raw=await req.text();if(raw.length>16000)return reply({ok:false,error:"Request too large"},413);
 let parsed;try{parsed=JSON.parse(raw)}catch{return reply({ok:false,error:"Invalid JSON"},400)}
 const b=unwrapPayload(parsed);
 const providedPhone=phoneText(b.phone);
 // Only clearly missing placeholders may fall back to caller ID. A nonempty
 // invalid callback (e.g. one with an extension) still requires correction.
 const missingCallback=!providedPhone||/^(unknown|not provided|not available|unavailable|n\/?a|none|null|no number)$/i.test(providedPhone);
 const digits=missingCallback?usDigits(b.customer_number):usDigits(providedPhone);
 if(!digits)return reply({ok:false,error:"A valid US callback number is required"},400);
 const phone="+1"+digits, message=clean(b.message,3000),service=clean(b.service,100),name=clean(b.name,120)||"Unknown Caller";
 if(!message)return reply({ok:false,error:"Issue summary is required"},400);
 const address=clean(b.address,300),city=clean(b.city),issue=[service,message].filter(Boolean).join(" — ");
 const urgent=b.urgency==="emergency"||/emergency|flood|burst|sewage|sewer backup|gas (smell|leak)|smell gas|no water|gushing/i.test(issue);
 const {data:org,error:oe}=await sb.from("organizations").select("id").eq("slug","plumbing-paramedic-911").eq("active",true).single();if(oe||!org)throw Error("Company unavailable");
 const callId=clean(b.call_id,80);
 const now=Date.now(),bucket=Math.floor(now/600000),keyBase="darla|"+org.id+"|"+phone+"|"+issue+"|"+address+"|"+(callId||"")+"|";
 let requestKey=await hash(keyBase+bucket);
 const previousKey=await hash(keyBase+(bucket-1));
 let {data:intake,error:ie}=await sb.from("receptionist_intake").select("id,request_key,call_session_id").in("request_key",[requestKey,previousKey]).gte("created_at",new Date(now-600000).toISOString()).order("created_at",{ascending:false}).limit(1).maybeSingle();if(ie)throw ie;
 if(intake)requestKey=intake.request_key;
 const externalCallId=callId?("vapi:"+callId):("darla-intake:"+requestKey);
 const {data:existingSession,error:sessionLookupError}=await sb.from("call_sessions").select("id,ai_summary,caller_name,caller_phone,emergency,status,raw_payload").eq("external_call_id",externalCallId).maybeSingle();
 if(sessionLookupError)throw sessionLookupError;
 const priorSummary=clean(existingSession?.ai_summary,3000);
 const existingPayload=asObject(existingSession?.raw_payload);
 // Hash each exact issue independently. Delimiters inside a customer's words
 // no longer cause retries to append the issue again.
 const priorHashes=Array.isArray(existingPayload.darla_issue_hashes)
  ?existingPayload.darla_issue_hashes.filter((v):v is string=>typeof v==="string"&&/^[a-f0-9]{64}$/.test(v)).slice(-50):[];
 const issueHash=await hash(issue);
 const priorParts=priorSummary?priorSummary.split(" | "):[];
 const alreadyCaptured=priorHashes.includes(issueHash)||priorSummary===issue||priorParts.includes(issue);
 const mergedSummary=!priorSummary?issue:alreadyCaptured?priorSummary:clean(priorSummary+" | "+issue,3000);
 const issueHashes=[...new Set([...priorHashes,issueHash])].slice(-50);
 const mergedName=name!=="Unknown Caller"?name:(clean(existingSession?.caller_name,120)||name);
 const {data:session,error:se}=await sb.from("call_sessions").upsert({
  organization_id:org.id,
  external_call_id:externalCallId,
  provider:"vapi",
  direction:"inbound",
  status:existingSession?.status&&existingSession.status!=="in_progress"?existingSession.status:"in_progress",
  caller_phone:phone||existingSession?.caller_phone,
  caller_name:mergedName,
  ai_summary:mergedSummary,
  emergency:Boolean(existingSession?.emergency)||urgent,
  raw_payload:{
   ...(existingSession?.raw_payload&&typeof existingSession.raw_payload==="object"?existingSession.raw_payload:{}),
   source:"darla-lead-capture",
   form_id:clean(b.form_id,80)||"darla_vapi_receptionist",
   source_page:clean(b.source_page,120)||"vapi://darla-inbound",
   call_id:callId||null,
   darla_issue_hashes:issueHashes
  }
 },{onConflict:"external_call_id"}).select("id").single();if(se)throw se;
 if(!intake){
 const {data,error}=await sb.from("receptionist_intake").insert({organization_id:org.id,call_session_id:session.id,request_key:requestKey,caller_name:name,phone,address_line1:address||null,city:city||null,state:"SC",issue_summary:issue,urgency:urgent?"emergency":"routine",processing_status:"needs_review",booked:false,access_notes:"Darla voice intake; schedule and dispatch require separate confirmation."}).select("id").single();
 if(error&&error.code!=="23505")throw error;
 if(error){const r=await sb.from("receptionist_intake").select("id").eq("request_key",requestKey).single();if(r.error)throw r.error;intake=r.data;}else intake=data;
 }
 const {data:crm,error:ce}=await sb.rpc("process_receptionist_intake",{p_intake_id:intake!.id});
 if(ce){console.error("Darla processing failed",ce.code);return reply({ok:false,intake_saved:true,request_id:intake!.id,crm_processed:false,error:"Intake saved but CRM processing needs office review"},503);}
 return reply({ok:true,saved:true,request_id:intake!.id,crm_processed:true,lead_id:crm?.lead_id,call_session_id:session.id,appointment_confirmed:false,notification_sent:false});
 }catch(e){console.error("Darla lead capture",e instanceof Error?e.message:"error");return reply({ok:false,error:"Could not complete intake. Do not claim it was saved."},500);}
});
