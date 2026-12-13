// Website lead capture, version 6.
// Same behavior as the deployed function, plus optional analytics_visitor_id and
// analytics_session_id. Deploy only with --no-verify-jwt, after docs/insights.sql.
// If those columns are not in the database yet, the insert retries without them
// so a lead is still saved.
import "jsr:@supabase/functions-js/edge-runtime.d.ts";
import {createClient} from "npm:@supabase/supabase-js@2.57.4";
const origins=new Set(["https://plumbingparamedic911.com","https://www.plumbingparamedic911.com"]);
const hosts=new Set(["plumbingparamedic911.com","www.plumbingparamedic911.com"]);
const clean=(v:unknown,n=200)=>typeof v==="string"?v.trim().slice(0,n):"";
const hash=async(s:string)=>Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s)))).map(v=>v.toString(16).padStart(2,"0")).join("");
const anonId=(v:unknown)=>/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i.test(clean(v,80))?clean(v,80).toLowerCase():null;
// reCAPTCHA (score-based, no challenge). Only enforced once RECAPTCHA_SECRET_KEY is set.
// Missing token is allowed unless RECAPTCHA_REQUIRED=true (lets cached old app.js keep working during rollout).
// Google outage/timeouts fail open so real customer leads are never lost.
const MIN_SCORE=Number(Deno.env.get("RECAPTCHA_MIN_SCORE")||"0.3");
async function recaptcha(token:string):Promise<"pass"|"block">{
 const secret=Deno.env.get("RECAPTCHA_SECRET_KEY");
 if(!secret)return "pass";
 if(!token)return Deno.env.get("RECAPTCHA_REQUIRED")==="true"?"block":"pass";
 try{
  const r=await fetch("https://www.google.com/recaptcha/api/siteverify",{method:"POST",body:new URLSearchParams({secret,response:token}),signal:AbortSignal.timeout(5000)});
  if(!r.ok)return "pass";
  const v=await r.json();
  console.log("recaptcha",JSON.stringify({success:v.success,score:v.score,action:v.action,hostname:v.hostname,errors:v["error-codes"]}));
  if(v.success!==true)return "block";
  if(v.hostname&&!hosts.has(v.hostname))return "block";
  if(typeof v.score==="number"&&v.score<MIN_SCORE)return "block";
  return "pass";
 }catch(e){console.error("recaptcha verify unavailable",String(e));return "pass"}
}
Deno.serve(async(req:Request)=>{
 const origin=req.headers.get("origin");
 const headers={"Content-Type":"application/json","Access-Control-Allow-Origin":origin&&origins.has(origin)?origin:"https://plumbingparamedic911.com","Access-Control-Allow-Headers":"content-type","Access-Control-Allow-Methods":"GET, POST, OPTIONS","Vary":"Origin"};
 const reply=(body:unknown,status=200)=>new Response(JSON.stringify(body),{status,headers});
 if(req.method==="OPTIONS")return reply({});
 if(req.method==="GET")return reply({ok:true,service:"website-lead-capture",version:6,recaptcha:!!Deno.env.get("RECAPTCHA_SECRET_KEY")});
 if(req.method!=="POST")return reply({error:"Method not allowed"},405);
 if(!origin||!origins.has(origin))return reply({error:"Origin not allowed"},403);
 try{
 const raw=await req.text();if(raw.length>16000)return reply({error:"Request too large"},413);
 let b;try{b=JSON.parse(raw)}catch{return reply({error:"Invalid JSON"},400)}
 if(clean(b.website)||clean(b.company_website)||clean(b.botcheck))return reply({ok:true});
 if(await recaptcha(clean(b.recaptcha_token,4000))==="block")return reply({error:"We couldn't verify this request. Please call (864) 446-8911 and we'll help you right away."},403);
 let digits=clean(b.phone).replace(/[^0-9]/g,"");if(digits.length===11&&digits.startsWith("1"))digits=digits.slice(1);
 if(digits.length!==10)return reply({error:"Please enter a valid US phone number."},400);
 const phone="+1"+digits,name=clean(b.name,120)||"Website Customer",email=clean(b.email),city=clean(b.city),address=clean(b.address||b.address_line1),service=clean(b.service),message=clean(b.message,3000);
 if(email&&!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email))return reply({error:"Please enter a valid email."},400);
 if(!service&&!message)return reply({error:"Tell us what plumbing help you need."},400);
 const key=Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")||JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS")||"{}").default;
 const sb=createClient(Deno.env.get("SUPABASE_URL")!,key,{auth:{persistSession:false,autoRefreshToken:false}});
 const {data:org,error:oe}=await sb.from("organizations").select("id").eq("slug","plumbing-paramedic-911").eq("active",true).single();if(oe||!org)throw Error("Company unavailable");
 const ip=req.headers.get("cf-connecting-ip")||req.headers.get("x-forwarded-for")?.split(",")[0]?.trim()||"unknown",ipHash=await hash(ip);
 const {count,error:ce}=await sb.from("website_lead_rate_limits").select("id",{count:"exact",head:true}).eq("ip_hash",ipHash).gte("created_at",new Date(Date.now()-3600000).toISOString());if(ce)throw ce;
 if((count||0)>=10)return reply({error:"Too many requests. Please call (864) 446-8911."},429);
 const {error:rateError}=await sb.from("website_lead_rate_limits").insert({ip_hash:ipHash});if(rateError)throw rateError;
 const issue=[service,message].filter(Boolean).join(" — "),emergency=/emergency|flood|burst|sewage|sewer backup|gas (smell|leak)|smell gas|no water|gushing/i.test(issue);
 const requestKey=await hash(org.id+"|"+phone+"|"+issue+"|"+address+"|"+Math.floor(Date.now()/600000));
 let {data:existing,error:lookupError}=await sb.from("receptionist_intake").select("id").eq("request_key",requestKey).maybeSingle();if(lookupError)throw lookupError;
 if(!existing){
 const intakeRow:Record<string,unknown>={organization_id:org.id,request_key:requestKey,caller_name:name,phone,email:email||null,address_line1:address||null,city:city||null,state:"SC",issue_summary:issue,urgency:emergency?"emergency":"routine",processing_status:"needs_review",booked:false,access_notes:"Website request: "+clean(b.source_page)+". Office confirmation required.",analytics_visitor_id:anonId(b.analytics_visitor_id),analytics_session_id:anonId(b.analytics_session_id)};
 let inserted=await sb.from("receptionist_intake").insert(intakeRow).select("id").single();
 if(inserted.error&&/analytics_visitor_id|analytics_session_id/.test(inserted.error.message||"")){
  delete intakeRow.analytics_visitor_id;delete intakeRow.analytics_session_id;
  inserted=await sb.from("receptionist_intake").insert(intakeRow).select("id").single();
 }
 const {data,error}=inserted;
 if(error&&error.code!=="23505")throw error;
 if(error){const retry=await sb.from("receptionist_intake").select("id").eq("request_key",requestKey).single();if(retry.error)throw retry.error;existing=retry.data}else existing=data;
 }
 const {error:processError}=await sb.rpc("process_receptionist_intake",{p_intake_id:existing!.id});
 // Intake is durable even when downstream processing needs staff attention.
 if(processError)console.error("Website intake needs processing",existing!.id,processError.code);
 return reply({ok:true,request_id:existing!.id,emergency,appointment_confirmed:false,message:"Request received. The office will confirm availability. For urgent service, call (864) 446-8911."},201);
 }catch(e){console.error("Website intake error",e);return reply({error:"Could not save your request. Please call (864) 446-8911."},500)}
});
