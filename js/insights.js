/* PP911 Insights tracker. Same-origin, no cookies, no third-party calls except
 * the first-party Supabase ingest function. Anonymous ids live in localStorage
 * and sessionStorage. Do Not Track and Global Privacy Control turn it off.
 */
(function(root){
  'use strict';
  var EVENT_NAMES=['page_view','call_click','contact_click','form_start','form_submit','calculator_use','special_view','financing_view','membership_view','shop_view','product_click','experiment_exposure','experiment_conversion'];
  var PROP_KEYS=['form_id','surface','experiment','variant','page_kind','link_kind'];
  var UUID=/^[0-9a-f]{8}-[0-9a-f]{4}-[1-8][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  var EMAIL=/[^\s@]+@[^\s@]+\.[^\s@]+/;
  var PHONE=/(?:\+?\d[\d\s().-]{6,}\d)/;

  function privacyBlocked(nav, win){
    nav=nav||{}; win=win||{};
    var dnt=nav.doNotTrack||win.doNotTrack||nav.msDoNotTrack;
    if(dnt==='1'||dnt==='yes') return true;
    if(nav.globalPrivacyControl===true) return true;
    return false;
  }
  function digitCount(value){return (String(value).match(/\d/g)||[]).length}
  function safeSlug(value){
    var raw=String(value==null?'':value);
    if(!raw.trim()||EMAIL.test(raw)||PHONE.test(raw)||digitCount(raw)>=7) return '';
    return raw.trim().toLowerCase().replace(/[^a-z0-9_-]/g,'').slice(0,64);
  }
  function cleanToken(value){
    var raw=String(value==null?'':value).trim().slice(0,80);
    if(!raw||EMAIL.test(raw)||PHONE.test(raw)||digitCount(raw)>=7) return '';
    if(!/^[\w .|+:/-]{1,80}$/.test(raw)) return '';
    return raw;
  }
  function cleanPage(pathname){
    var p=String(pathname||'/');
    var hash=p.indexOf('#'); if(hash>=0) p=p.slice(0,hash);
    var q=p.indexOf('?'); if(q>=0) p=p.slice(0,q);
    if(!p.startsWith('/')) p='/'+p;
    if(p.length>300||/@|%40/i.test(p)) return '/';
    return p;
  }
  function cleanReferrer(ref, selfHost){
    if(!ref) return '';
    try{
      var url=new URL(String(ref));
      if(url.protocol!=='https:'&&url.protocol!=='http:') return '';
      if(selfHost&&url.host===selfHost) return '';
      if(url.username||url.password) return '';
      var bare=(url.origin+url.pathname).slice(0,300);
      if(EMAIL.test(bare)||PHONE.test(bare)) return '';
      return bare;
    }catch(e){return ''}
  }
  function allowProperties(input){
    var out={}, src=input&&typeof input==='object'&&!Array.isArray(input)?input:{};
    PROP_KEYS.forEach(function(key){
      if(src[key]==null) return;
      var slug=safeSlug(src[key]);
      if(slug) out[key]=slug;
    });
    return out;
  }
  function deviceType(width, ua){
    var w=Number(width)||0, u=String(ua||'');
    if(w>0&&w<768) return 'mobile';
    if(/ipad|tablet/i.test(u)||(w>=768&&w<1024)) return 'tablet';
    if(/mobi|iphone|android/i.test(u)) return 'mobile';
    return 'desktop';
  }
  function hash32(text){
    var h=2166136261;
    for(var i=0;i<text.length;i++){h^=text.charCodeAt(i);h=Math.imul(h,16777619)}
    return h>>>0;
  }
  function assignVariant(visitorId, experimentKey, variants){
    if(!visitorId||!Array.isArray(variants)) return null;
    var clean=[];
    variants.forEach(function(item){var slug=safeSlug(item); if(slug&&clean.indexOf(slug)<0) clean.push(slug)});
    if(clean.length<2) return null;
    clean.sort();
    var key=safeSlug(experimentKey);
    if(!key) return null;
    return clean[hash32(String(visitorId)+'|'+key)%clean.length];
  }
  function buildEvent(name, properties, context, nav){
    context=context||{};
    if(privacyBlocked(nav||{}, {})) return null;
    if(EVENT_NAMES.indexOf(name)<0) return null;
    if(!UUID.test(context.event_id||'')||!UUID.test(context.visitor_id||'')||!UUID.test(context.session_id||'')) return null;
    return {
      event_id:String(context.event_id).toLowerCase(),
      event_name:name,
      properties:allowProperties(properties),
      visitor_id:String(context.visitor_id).toLowerCase(),
      session_id:String(context.session_id).toLowerCase(),
      page:cleanPage(context.page),
      referrer:cleanReferrer(context.referrer, context.host||''),
      utm_source:cleanToken(context.utm_source),
      utm_medium:cleanToken(context.utm_medium),
      utm_campaign:cleanToken(context.utm_campaign),
      utm_term:cleanToken(context.utm_term),
      utm_content:cleanToken(context.utm_content),
      device:['mobile','tablet','desktop'].indexOf(context.device)>=0?context.device:'desktop'
    };
  }
  function buildBatch(org, events){
    var slug=safeSlug(org)||'plumbing-paramedic-911';
    return {org:slug, events:(events||[]).filter(Boolean).slice(0,20)};
  }
  function eventsForClick(target){
    target=target||{};
    var names=[], href=String(target.href||''), path='', rel=String(target.rel||''), host='';
    if(target.inCalculator) names.push('calculator_use');
    if(href.indexOf('tel:')===0) names.push('call_click');
    else {
      try{
        var url=new URL(href, 'https://plumbingparamedic911.com');
        path=url.pathname;
        host=url.hostname;
      }catch(e){path='';host=''}
      if(path==='/contact'||path==='/contact/') names.push('contact_click');
      if(target.product||rel.indexOf('sponsored')>=0||/(^|\.)amazon\.com$/i.test(host)) names.push('product_click');
    }
    return names;
  }
  var api={EVENT_NAMES:EVENT_NAMES, PROP_KEYS:PROP_KEYS, privacyBlocked:privacyBlocked, safeSlug:safeSlug, cleanToken:cleanToken, cleanPage:cleanPage, cleanReferrer:cleanReferrer, allowProperties:allowProperties, deviceType:deviceType, assignVariant:assignVariant, buildEvent:buildEvent, buildBatch:buildBatch, eventsForClick:eventsForClick};
  if(typeof module==='object'&&module.exports){module.exports=api; return}

  var ENDPOINT='https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/insights-ingest';
  var ORG='plumbing-paramedic-911';
  var IDLE=30*60*1000;
  if(privacyBlocked(navigator, window)||String(location.pathname||'').indexOf('/ops')===0){
    root.PP911Insights={privacyBlocked:function(){return true}, track:function(){}, variant:function(_k, variants){return variants&&variants[0]||null}, visitorId:function(){return null}, sessionId:function(){return null}};
    return;
  }
  function storeGet(area, key){try{return area.getItem(key)}catch(e){return null}}
  function storeSet(area, key, value){try{area.setItem(key, value); return true}catch(e){return false}}
  function visitorId(){
    var id=storeGet(localStorage,'pp911_vid');
    if(!UUID.test(id||'')){id=(crypto.randomUUID?crypto.randomUUID():''); if(!UUID.test(id)||!storeSet(localStorage,'pp911_vid',id)) return null}
    return id.toLowerCase();
  }
  function sessionId(){
    var now=Date.now(), id=storeGet(sessionStorage,'pp911_sid'), at=Number(storeGet(sessionStorage,'pp911_sid_at')||0);
    if(!UUID.test(id||'')||!at||now-at>IDLE){id=crypto.randomUUID?crypto.randomUUID():''; if(!UUID.test(id)||!storeSet(sessionStorage,'pp911_sid',id)) return null}
    storeSet(sessionStorage,'pp911_sid_at',String(now));
    return id.toLowerCase();
  }
  function context(){
    var params; try{params=new URLSearchParams(location.search)}catch(e){params=new URLSearchParams()}
    var fresh={utm_source:cleanToken(params.get('utm_source')), utm_medium:cleanToken(params.get('utm_medium')), utm_campaign:cleanToken(params.get('utm_campaign')), utm_term:cleanToken(params.get('utm_term')), utm_content:cleanToken(params.get('utm_content'))};
    var stored={}; try{stored=JSON.parse(storeGet(sessionStorage,'pp911_utm')||'{}')||{}}catch(e){stored={}}
    if(fresh.utm_source||fresh.utm_medium||fresh.utm_campaign||fresh.utm_term||fresh.utm_content){stored=fresh; storeSet(sessionStorage,'pp911_utm',JSON.stringify(fresh))}
    var referrer=storeGet(sessionStorage,'pp911_ref');
    if(referrer==null){referrer=cleanReferrer(document.referrer, location.host); storeSet(sessionStorage,'pp911_ref', referrer)}
    return {page:location.pathname, referrer:referrer, host:location.host, utm_source:stored.utm_source, utm_medium:stored.utm_medium, utm_campaign:stored.utm_campaign, utm_term:stored.utm_term, utm_content:stored.utm_content, device:deviceType(window.innerWidth, navigator.userAgent)};
  }
  var queue=[], timer=null, calcTracked=false;
  function flush(){
    if(timer){clearTimeout(timer); timer=null}
    if(!queue.length) return;
    var events=queue.splice(0,20);
    try{fetch(ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(buildBatch(ORG,events)),keepalive:true,mode:'cors',credentials:'omit'}).catch(function(){})}catch(e){}
  }
  function sendNow(name, properties){
    var vid=visitorId(), sid=sessionId();
    if(!vid||!sid) return;
    var event=buildEvent(name, properties, Object.assign({event_id:crypto.randomUUID(), visitor_id:vid, session_id:sid}, context()), navigator);
    if(!event) return;
    try{fetch(ENDPOINT,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(buildBatch(ORG,[event])),keepalive:true,mode:'cors',credentials:'omit'}).catch(function(){})}catch(e){}
  }
  function track(name, properties){
    var vid=visitorId(), sid=sessionId();
    if(!vid||!sid) return;
    var event=buildEvent(name, properties, Object.assign({event_id:crypto.randomUUID(), visitor_id:vid, session_id:sid}, context()), navigator);
    if(!event) return;
    queue.push(event);
    if(name==='form_submit'||name==='call_click') recordConversions();
    if(queue.length>=20) flush();
    else if(!timer) timer=setTimeout(flush,1500);
  }
  function recordConversions(){
    var list=[]; try{list=JSON.parse(storeGet(localStorage,'pp911_exposed')||'[]')||[]}catch(e){list=[]}
    list.forEach(function(key){
      if(!key||storeGet(sessionStorage,'pp911_exp_conv_'+key)) return;
      storeSet(sessionStorage,'pp911_exp_conv_'+key,'1');
      track('experiment_conversion',{experiment:key, variant:storeGet(sessionStorage,'pp911_exp_'+key)||''});
    });
  }
  function variant(experimentKey, variants){
    var vid=visitorId();
    var chosen=assignVariant(vid, experimentKey, variants);
    if(!chosen) return variants&&variants[0]||null;
    var key=safeSlug(experimentKey);
    if(!storeGet(sessionStorage,'pp911_exp_'+key)){
      storeSet(sessionStorage,'pp911_exp_'+key, chosen);
      track('experiment_exposure',{experiment:key, variant:chosen});
      var list=[]; try{list=JSON.parse(storeGet(localStorage,'pp911_exposed')||'[]')||[]}catch(e){list=[]}
      if(list.indexOf(key)<0){list.push(key); storeSet(localStorage,'pp911_exposed',JSON.stringify(list.slice(-20)))}
    }
    return chosen;
  }
  document.addEventListener('click',function(event){
    var el=event.target&&event.target.closest?event.target.closest('a,button'):null;
    if(!el) return;
    var href=el.tagName==='A'?(el.getAttribute('href')||''):'';
    var product=el.getAttribute('data-shop-product')||'';
    eventsForClick({inCalculator:!!el.closest('.calc-wrapper'), href:href, rel:el.getAttribute('rel')||'', product:product}).forEach(function(name){
      if(name==='calculator_use'){if(calcTracked) return; calcTracked=true; track('calculator_use',{surface:'pricing_calculator'})}
      else if(name==='call_click') track('call_click',{link_kind:'phone'});
      else if(name==='contact_click') track('contact_click',{link_kind:'contact'});
      else if(name==='product_click') sendNow('product_click',{surface:product||'amazon', link_kind:'amazon', page_kind:String(location.pathname||'').indexOf('/shop')===0?'shop':'affiliate'});
    });
  },true);
  document.addEventListener('focusin',function(event){
    var form=event.target&&event.target.closest?event.target.closest('form.lead-form'):null;
    if(!form||form.dataset.pp911Started) return;
    form.dataset.pp911Started='1';
    track('form_start',{form_id:form.id||'lead_form'});
  },true);
  window.addEventListener('pagehide',flush);
  document.addEventListener('visibilitychange',function(){if(document.visibilityState==='hidden') flush()});
  track('page_view',{});
  if(location.pathname.indexOf('/specials/')===0) track('special_view',{page_kind:'special'});
  if(location.pathname.indexOf('/financing')===0) track('financing_view',{page_kind:'financing'});
  if(location.pathname.indexOf('/membership')===0) track('membership_view',{page_kind:'membership'});
  if(location.pathname==='/shop'||location.pathname==='/shop/') sendNow('shop_view',{page_kind:'shop'});
  root.PP911Insights={privacyBlocked:function(){return false}, track:track, variant:variant, visitorId:visitorId, sessionId:sessionId, flush:flush};
})(typeof window==='object'?window:globalThis);
