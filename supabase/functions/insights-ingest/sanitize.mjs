/* Shared by the ingest function and node tests. Rejects anything that is not
 * an allowlisted analytics field. City and organization are added by the
 * function, never accepted from the browser.
 */
export const EVENT_NAMES = ['page_view','call_click','contact_click','form_start','form_submit','calculator_use','special_view','financing_view','membership_view','shop_view','product_click','experiment_exposure','experiment_conversion'];
export const PROP_KEYS = ['form_id','surface','experiment','variant','page_kind','link_kind'];
const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
const EMAIL = /[^\s@]+@[^\s@]+\.[^\s@]+/;
const PHONE = /(?:\+?\d[\d\s().-]{6,}\d)/;

function digits(value){return (String(value).match(/\d/g)||[]).length}
export function safeSlug(value){
  const raw = String(value ?? '');
  if(!raw.trim() || EMAIL.test(raw) || PHONE.test(raw) || digits(raw) >= 7) return '';
  return raw.trim().toLowerCase().replace(/[^a-z0-9_-]/g,'').slice(0,64);
}
export function cleanToken(value){
  const raw = String(value ?? '').trim().slice(0,80);
  if(!raw || EMAIL.test(raw) || PHONE.test(raw) || digits(raw) >= 7) return '';
  if(!/^[\w .|+:/-]{1,80}$/.test(raw)) return '';
  return raw;
}
export function cleanPage(pathname){
  let p = String(pathname || '/');
  const hash = p.indexOf('#'); if(hash >= 0) p = p.slice(0, hash);
  const q = p.indexOf('?'); if(q >= 0) p = p.slice(0, q);
  if(!p.startsWith('/')) p = '/' + p;
  if(p.length > 300 || /@|%40/i.test(p)) return '/';
  return p;
}
export function cleanReferrer(ref){
  if(!ref) return '';
  try {
    const url = new URL(String(ref));
    if(url.protocol !== 'https:' && url.protocol !== 'http:') return '';
    if(url.username || url.password) return '';
    const bare = (url.origin + url.pathname).slice(0,300);
    if(EMAIL.test(bare) || PHONE.test(bare)) return '';
    return bare;
  } catch { return '' }
}
export function sanitizeEvent(input){
  if(!input || typeof input !== 'object') return null;
  if(!EVENT_NAMES.includes(input.event_name)) return null;
  if(!UUID.test(input.event_id || '') || !UUID.test(input.visitor_id || '') || !UUID.test(input.session_id || '')) return null;
  const src = input.properties && typeof input.properties === 'object' && !Array.isArray(input.properties) ? input.properties : {};
  const properties = {};
  for(const key of PROP_KEYS){
    if(typeof src[key] !== 'string') continue;
    const slug = safeSlug(src[key]);
    if(slug) properties[key] = slug;
  }
  const device = ['mobile','tablet','desktop'].includes(input.device) ? input.device : 'desktop';
  return {
    event_id: String(input.event_id).toLowerCase(),
    event_name: input.event_name,
    properties,
    visitor_id: String(input.visitor_id).toLowerCase(),
    session_id: String(input.session_id).toLowerCase(),
    page: cleanPage(input.page),
    referrer: cleanReferrer(input.referrer) || null,
    utm_source: cleanToken(input.utm_source) || null,
    utm_medium: cleanToken(input.utm_medium) || null,
    utm_campaign: cleanToken(input.utm_campaign) || null,
    utm_term: cleanToken(input.utm_term) || null,
    utm_content: cleanToken(input.utm_content) || null,
    device
  };
}
export function sanitizeBatch(body){
  if(!body || typeof body !== 'object') return {org:'', events:[]};
  const org = String(body.org || '').trim().toLowerCase();
  if(!/^[a-z0-9-]{3,80}$/.test(org)) return {org:'', events:[]};
  const list = Array.isArray(body.events) ? body.events.slice(0, 20) : [];
  const events = [];
  const seen = new Set();
  for(const item of list){
    const row = sanitizeEvent(item);
    if(!row || seen.has(row.event_id)) continue;
    seen.add(row.event_id);
    events.push(row);
  }
  return {org, events};
}
export function cityFromHeader(value){
  let city = String(value || '').trim();
  try { city = decodeURIComponent(city); } catch { /* keep the raw header */ }
  city = city.trim().slice(0, 80);
  if(!city || city === 'XX' || /\d/.test(city)) return null;
  if(!/^[A-Za-z][A-Za-z .'-]{0,79}$/.test(city)) return null;
  return city;
}
