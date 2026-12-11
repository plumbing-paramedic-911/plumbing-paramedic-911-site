const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const root=path.join(__dirname,'..');
const tracker=require('../js/insights.js');
const report=require('../ops/insights.js');

const visitor='22222222-2222-4222-8222-222222222222';
const session='33333333-3333-4333-8333-333333333333';
const eventId='11111111-1111-4111-8111-111111111111';
const ctx={
  event_id:eventId, visitor_id:visitor, session_id:session,
  page:'/contact/?email=a@b.com',
  referrer:'https://google.com/search?q=plumber&email=a@b.com',
  utm_source:'google', utm_medium:'cpc', utm_campaign:'winter', utm_term:'', utm_content:'',
  device:'mobile', host:'plumbingparamedic911.com'
};

test('page view payload keeps campaign fields and drops contact details',()=>{
  const event=tracker.buildEvent('form_submit',{
    form_id:'contact',
    name:'Eric Callaway',
    phone:'(864) 446-8911',
    email:'plumbing@paramedic.test',
    address:'13 Callaway Dr',
    message:'leaking sink',
    city:'Abbeville'
  }, ctx, {doNotTrack:'0'});
  assert.equal(event.event_name,'form_submit');
  assert.equal(event.visitor_id,visitor);
  assert.equal(event.session_id,session);
  assert.equal(event.page,'/contact/');
  assert.equal(event.referrer,'https://google.com/search');
  assert.equal(event.utm_source,'google');
  assert.equal(event.utm_medium,'cpc');
  assert.equal(event.utm_campaign,'winter');
  assert.equal(event.device,'mobile');
  assert.deepEqual(event.properties,{form_id:'contact'});
  assert.equal('city' in event, false);
  const packed=JSON.stringify(event);
  assert.equal(packed.includes('@'), false);
  assert.equal(packed.includes('Callaway'), false);
  assert.equal(packed.includes('446'), false);
  assert.equal(packed.includes('leaking'), false);
  const batch=tracker.buildBatch('plumbing-paramedic-911',[event]);
  assert.equal(batch.org,'plumbing-paramedic-911');
  assert.equal(batch.events.length,1);
});

test('a calculator call link counts as calculator use and a call',()=>{
  assert.deepEqual(tracker.eventsForClick({inCalculator:true, href:'tel:+18644468911'}), ['calculator_use','call_click']);
  assert.deepEqual(tracker.eventsForClick({inCalculator:true, href:'#estimate'}), ['calculator_use']);
  assert.deepEqual(tracker.eventsForClick({inCalculator:false, href:'tel:+18644468911'}), ['call_click']);
  assert.deepEqual(tracker.eventsForClick({inCalculator:false, href:'/contact/'}), ['contact_click']);
  assert.deepEqual(tracker.eventsForClick({href:'https://www.amazon.com/dp/B0987FCQQW?tag=plumbparamedi-20', rel:'sponsored noopener noreferrer', product:'waterdrop-g3p800'}), ['product_click']);
  assert.deepEqual(tracker.eventsForClick({href:'tel:+18644468911', rel:'sponsored', product:'waterdrop-g3p800'}), ['call_click']);
});

test('Do Not Track and Global Privacy Control produce no event',()=>{
  assert.equal(tracker.privacyBlocked({doNotTrack:'1'}, {}), true);
  assert.equal(tracker.privacyBlocked({}, {doNotTrack:'1'}), true);
  assert.equal(tracker.privacyBlocked({globalPrivacyControl:true}, {}), true);
  assert.equal(tracker.buildEvent('page_view', {}, ctx, {doNotTrack:'1'}), null);
  assert.equal(tracker.buildEvent('not_an_event', {}, ctx, {}), null);
});

test('device class and experiment assignment stay stable',()=>{
  assert.equal(tracker.deviceType(390, ''), 'mobile');
  assert.equal(tracker.deviceType(800, ''), 'tablet');
  assert.equal(tracker.deviceType(1280, ''), 'desktop');
  assert.equal(tracker.deviceType(1280, 'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)'), 'mobile');
  const first=tracker.assignVariant(visitor, 'dispatch-promise', ['control','plain']);
  assert.equal(first, tracker.assignVariant(visitor, 'dispatch-promise', ['plain','control']));
  assert.ok(first==='control'||first==='plain');
  const counts={control:0, plain:0};
  for(let i=0;i<400;i++){
    const id=`44444444-4444-4444-8444-${String(i).padStart(12,'0')}`;
    counts[tracker.assignVariant(id, 'hero', ['control','plain'])]++;
  }
  assert.ok(counts.control>120&&counts.plain>120);
});

test('tracker source does not set cookies or call a third-party collector',()=>{
  const source=fs.readFileSync(path.join(root,'js/insights.js'),'utf8');
  assert.equal(source.includes('document.cookie'), false);
  assert.equal(source.includes('googletagmanager'), false);
  assert.match(source, /wuwgvtjktppjueiykcww\.supabase\.co\/functions\/v1\/insights-ingest/);
  const ingest=fs.readFileSync(path.join(root,'supabase/functions/insights-ingest/index.ts'),'utf8');
  assert.equal(/x-forwarded-for|cf-connecting-ip/i.test(ingest), false);
  assert.match(ingest, /insights_take_budget/);
  const budget=fs.readFileSync(path.join(root,'docs/insights.sql'),'utf8');
  assert.match(budget, /insights_take_budget/);
  assert.equal(/cf-connecting-ip|x-forwarded-for/i.test(budget.slice(budget.indexOf('insights_take_budget'))), false);
  const csp=fs.readFileSync(path.join(root,'.htaccess'),'utf8');
  assert.match(csp, /wuwgvtjktppjueiykcww\.supabase\.co/);
});

test('server sanitizer matches the browser allowlist and refuses personal fields',async()=>{
  const server=await import(pathToFileURL(path.join(root,'supabase/functions/insights-ingest/sanitize.mjs')).href);
  assert.deepEqual(server.EVENT_NAMES, tracker.EVENT_NAMES);
  assert.deepEqual(server.PROP_KEYS, tracker.PROP_KEYS);
  const row=server.sanitizeEvent({
    event_id:eventId, event_name:'form_submit', visitor_id:visitor, session_id:session,
    page:'/contact/?email=a@b.com', referrer:'https://evil.example/path?email=a@b.com',
    utm_source:'newsletter', device:'desktop', city:'Abbeville',
    properties:{form_id:'contact', email:'a@b.com', phone:'8645551212', name:'Eric', address:'13 Callaway Dr'}
  });
  assert.deepEqual(row.properties,{form_id:'contact'});
  assert.equal(row.referrer,'https://evil.example/path');
  assert.equal('city' in row, false);
  assert.equal(JSON.stringify(row).includes('@'), false);
  assert.equal(server.sanitizeEvent({...row, event_name:'purchase'}), null);
  const batch=server.sanitizeBatch({org:'plumbing-paramedic-911', events:[row, row, {event_name:'nope'}]});
  assert.equal(batch.events.length,1);
  assert.equal(server.sanitizeBatch({org:'not a slug', events:[row]}).org, '');
  assert.equal(server.cityFromHeader('Abbeville'), 'Abbeville');
  assert.equal(server.cityFromHeader('Abbeville 29620'), null);
  assert.equal(server.cityFromHeader('8.8.8.8'), null);
});

test('funnel, sources, and repeat customers use office records without personal fields',()=>{
  const built=report.buildReport({
    from:'2026-12-01T05:00:00.000Z', to:'2026-12-02T05:00:00.000Z',
    events:[
      {event_name:'page_view', visitor_id:'v1', page:'/', utm_source:'google', device:'mobile', city:'Abbeville', created_at:'2026-12-01T15:00:00.000Z', properties:{}},
      {event_name:'calculator_use', visitor_id:'v1', page:'/pricing/', created_at:'2026-12-01T15:01:00.000Z', properties:{surface:'pricing_calculator'}},
      {event_name:'form_submit', visitor_id:'v1', page:'/contact/', created_at:'2026-12-01T15:02:00.000Z', properties:{form_id:'contact'}},
      {event_name:'page_view', visitor_id:'v2', page:'/pricing/', referrer:'https://facebook.com/ads', device:'desktop', created_at:'2026-12-01T16:00:00.000Z', properties:{}}
    ],
    leads:[
      {id:'l1', source:'website', status:'booked', created_at:'2026-12-01T15:03:00.000Z', analytics_visitor_id:'v1', customer_id:'c1', is_test:false},
      {id:'l2', source:'website', status:'new', created_at:'2026-12-01T15:04:00.000Z', analytics_visitor_id:'v2', customer_id:'c2', is_test:false, caller_name:'Should Not Render'},
      {id:'l3', source:'website', status:'spam', created_at:'2026-12-01T15:05:00.000Z', analytics_visitor_id:'v1', customer_id:null, is_test:false}
    ],
    appointments:[{id:'a1', lead_id:'l1', customer_id:'c1', status:'scheduled', created_at:'2026-12-01T15:06:00.000Z'}],
    work_orders:[],
    invoices:[
      {id:'i1', customer_id:'c1', status:'paid', total:100, created_at:'2026-12-01T18:00:00.000Z'},
      {id:'i2', customer_id:'c1', status:'paid', total:50, created_at:'2026-11-01T18:00:00.000Z'},
      {id:'i3', customer_id:'c2', status:'draft', total:999, created_at:'2026-12-01T18:00:00.000Z'}
    ]
  });
  const step=key=>built.funnel.find(s=>s.key===key).value;
  assert.equal(step('visits'), 2);
  assert.equal(step('calculator'), 1);
  assert.equal(step('contact'), 1);
  assert.equal(step('leads'), 2);
  assert.equal(step('booked'), 1);
  assert.equal(step('revenue'), 100);
  assert.equal(built.sources.find(s=>s.source==='google').visitors, 1);
  const repeated=report.buildReport({
    from:'2026-12-01T05:00:00.000Z', to:'2026-12-02T05:00:00.000Z',
    events:[
      {event_name:'page_view', visitor_id:'v1', page:'/', utm_source:'google', created_at:'2026-12-01T15:00:00.000Z', properties:{}},
      {event_name:'page_view', visitor_id:'v1', page:'/pricing/', utm_source:'google', created_at:'2026-12-01T15:05:00.000Z', properties:{}}
    ],
    leads:[{id:'l-unknown', source:'website', status:'new', created_at:'2026-12-01T16:00:00.000Z', analytics_visitor_id:'missing-visit', customer_id:'c9', is_test:false}],
    appointments:[], work_orders:[], invoices:[]
  });
  assert.equal(repeated.sources.find(s=>s.source==='google').visitors, 1);
  assert.equal(repeated.campaigns.find(s=>s.source==='unknown').leads, 1);
  assert.equal(repeated.campaigns.some(s=>s.source==='direct'), false);
  assert.equal(built.sources.find(s=>s.source==='facebook.com').visitors, 1);
  assert.equal(built.retention.repeatCustomers, 1);
  assert.equal(built.retention.repeatRevenue, 150);
  assert.equal(built.retention.invoicedCustomers, 1);
  const html=report.render(built);
  assert.equal(html.includes('Should Not Render'), false);
  assert.equal(html.includes('999'), false);
  assert.match(html, /\$100\.00/);
});

test('sample preview is deterministic and renders escaped fictional charts',()=>{
  const built=report.buildReport(report.sampleInput(30, '2026-12-11T05:00:00.000Z'));
  const step=key=>built.funnel.find(s=>s.key===key).value;
  assert.equal(step('visits'), 30);
  assert.equal(step('calculator'), 10);
  assert.equal(step('contact'), 6);
  assert.equal(step('leads'), 7);
  assert.equal(step('booked'), 3);
  assert.equal(step('revenue'), 690);
  assert.equal(built.traffic.reduce((sum,day)=>sum+day.views,0), 30);
  assert.equal(built.retention.repeatCustomers, 1);
  assert.equal(built.retention.invoicedCustomers, 3);
  assert.equal(built.retention.repeatRevenue, 680);
  assert.equal(built.leadSources.find(s=>s.source==='website').booked, 3);
  assert.equal(built.experiments.reduce((sum,row)=>sum+row.exposures,0), 30);
  assert.equal(built.experiments.reduce((sum,row)=>sum+row.conversions,0), 6);
  assert.equal(JSON.stringify(built).includes('lead-spam'), false);
  const morning=report.buildReport({
    from:'2026-11-11T14:00:00.000Z', to:'2026-12-11T14:00:00.000Z',
    events:[{event_name:'page_view', visitor_id:'v-morning', page:'/', created_at:'2026-12-11T13:00:00.000Z', properties:{}}],
    leads:[], appointments:[], work_orders:[], invoices:[]
  });
  assert.equal(morning.traffic.at(-1).day, '2026-12-11');
  assert.equal(morning.traffic.at(-1).views, 1);
  const stray=report.buildReport({
    from:'2026-12-01T05:00:00.000Z', to:'2026-12-02T05:00:00.000Z',
    events:[
      {event_name:'experiment_exposure', visitor_id:'v1', created_at:'2026-12-01T15:00:00.000Z', properties:{experiment:'hero', variant:'control'}},
      {event_name:'experiment_conversion', visitor_id:'v1', created_at:'2026-12-01T16:00:00.000Z', properties:{experiment:'hero', variant:'control'}},
      {event_name:'experiment_conversion', visitor_id:'v2', created_at:'2026-12-01T16:05:00.000Z', properties:{experiment:'hero', variant:'control'}}
    ],
    leads:[], appointments:[], work_orders:[], invoices:[]
  });
  assert.equal(stray.experiments.length, 1);
  assert.equal(stray.experiments[0].exposures, 1);
  assert.equal(stray.experiments[0].conversions, 1);
  assert.ok(stray.experiments[0].rate<=1);
  const capped=report.buildReport({
    from:'2026-12-01T05:00:00.000Z', to:'2026-12-02T05:00:00.000Z',
    events:[], leads:[], appointments:[], work_orders:[],
    invoices:[{id:'newest', customer_id:'c1', status:'paid', total:100, created_at:'2026-12-01T18:00:00.000Z'}],
    retention:{invoicedCustomers:1, repeatCustomers:1, repeatRevenue:250, firstRevenue:0},
    window_revenue:{total:100, count:1},
    invoices_truncated:true
  });
  assert.equal(capped.retention.repeatCustomers, 1);
  assert.equal(capped.retention.repeatRevenue, 250);
  assert.equal(capped.funnel.find(s=>s.key==='revenue').value, 100);
  assert.match(report.render(capped), /still count every invoice/);
  const html=report.render(built,{sample:true});
  assert.match(html, /Sample data for layout preview/);
  assert.match(html, /\$690\.00/);
  assert.match(html, /<svg/);
  const hostile=report.render(report.buildReport({
    from:'2026-12-01T05:00:00.000Z', to:'2026-12-02T05:00:00.000Z',
    events:[{event_name:'page_view', visitor_id:'v', page:'/<script>', device:'desktop', created_at:'2026-12-01T15:00:00.000Z', properties:{}}],
    leads:[], appointments:[], work_orders:[], invoices:[]
  }));
  assert.equal(hostile.includes('<script>'), false);
  assert.match(hostile, /&lt;script&gt;/);
});

test('public form forwards only the anonymous ids and the privacy page mentions the tracker',()=>{
  const app=fs.readFileSync(path.join(root,'js/app.js'),'utf8');
  assert.match(app, /analytics_visitor_id:window\.PP911Insights&&window\.PP911Insights\.visitorId\(\)/);
  assert.match(app, /PP911Insights\.track\("form_submit",\{form_id:form\.id\|\|"lead_form"\}\)/);
  assert.equal(app.includes('PP911Insights.track("form_submit"') && app.includes('phone:'), true);
  const formTrack=app.slice(app.indexOf('PP911Insights.track("form_submit"'), app.indexOf('PP911Insights.track("form_submit"')+120);
  assert.equal(formTrack.includes('phone'), false);
  const privacy=fs.readFileSync(path.join(root,'tools/build.py'),'utf8');
  assert.match(privacy, /First-party analytics/);
  assert.match(privacy, /Do Not Track/);
  assert.match(privacy, /\/js\/app\.js\?v=20261210-insights1/);
  assert.equal(privacy.includes('20260923-crm2'), false);
  function htmlFiles(dir, out=[]){
    for(const entry of fs.readdirSync(dir,{withFileTypes:true})){
      if(entry.name==='ops'||entry.name==='node_modules'||entry.name.startsWith('.')) continue;
      const file=path.join(dir, entry.name);
      if(entry.isDirectory()) htmlFiles(file, out);
      else if(entry.name.endsWith('.html')) out.push(file);
    }
    return out;
  }
  for(const file of htmlFiles(root)){
    const text=fs.readFileSync(file,'utf8');
    if(!text.includes('/js/app.js')) continue;
    assert.match(text, /\/js\/app\.js\?v=20261210-insights1/, file);
    assert.equal(text.includes('/js/app.js"'), false, file);
  }
  const page=fs.readFileSync(path.join(root,'privacy/index.html'),'utf8');
  assert.match(page, /First-party analytics/);
});
