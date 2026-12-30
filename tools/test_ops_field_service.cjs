const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const vm=require('node:vm');
const billing=require('../ops/billing.js');
const schedule=require('../ops/schedule.js');
const fieldkit=require('../ops/fieldkit.js');
const est=require('../ops/estimator.js');

const BOOK={id:'a',code:'01-01',name:'Clear main drain',qty:1,std:400,mem:340,stdOt:560,memOt:476,taxable:true,kind:'service',option_level:'standard'};
const GOOD={id:'g',name:'Good repair',qty:1,std:200,taxable:true,kind:'service',option_level:'good'};
const BETTER={id:'b',name:'Better repair',qty:1,std:350,taxable:true,kind:'service',option_level:'better'};
const BEST={id:'c',name:'Best repair',qty:1,std:500,taxable:true,kind:'service',option_level:'best'};

test('invoice totals come from line items rather than a typed subtotal',()=>{
  const t=billing.totals({tax:7, amount_paid:20, items:[
    {description:'Drain', quantity:1, unit_price:100},
    {description:'Camera', quantity:2, unit_price:50}
  ]});
  assert.equal(t.subtotal,200);
  assert.equal(t.tax,7);
  assert.equal(t.total,207);
  assert.equal(t.balance,187);
});

test('payment status moves draft/sent to partial and paid, and leaves void alone',()=>{
  assert.equal(billing.statusFromPayments({status:'draft', total:100},[]),'draft');
  assert.equal(billing.statusFromPayments({status:'sent', total:100},[{amount:40}]),'partial');
  assert.equal(billing.statusFromPayments({status:'partial', total:100},[{amount:40},{amount:60}]),'paid');
  assert.equal(billing.statusFromPayments({status:'void', total:100},[{amount:100}]),'void');
  assert.equal(billing.displayStatus('partially_paid'),'partial');
});

test('printable invoices escape customer text and show QuickBooks/Square readiness fields',()=>{
  const html=billing.sheetHTML({
    invoice_number:12, title:'Water heater', status:'partial', tax:6, amount_paid:50,
    quickbooks_invoice_id:'QB-99', square_invoice_id:'SQ-11', billing_notes:'<script>x</script>',
    items:[{description:'Heater <install>', quantity:1, unit_price:100, sku:'WH-1'}]
  }, {customerName:'Pat <Lee>', payments:[{payment_method:'square', amount:50, reference:'SQPAY'}]});
  assert.doesNotMatch(html,/<script>/);
  assert.match(html,/Pat &lt;Lee&gt;/);
  assert.match(html,/Heater &lt;install&gt;/);
  assert.match(html,/QuickBooks QB-99/);
  assert.match(html,/Square SQ-11/);
  assert.match(html,/Balance/);
});

test('Good/Better/Best totals keep standard lines and isolate the chosen tier',()=>{
  const lines=[BOOK,GOOD,BETTER,BEST];
  assert.equal(est.optionTotals({lines}, 'good').subtotal,600);
  assert.equal(est.optionTotals({lines}, 'better').subtotal,750);
  assert.equal(est.optionTotals({lines}, 'best').subtotal,900);
  assert.deepEqual(est.linesForOption(lines,'better').map(l=>l.id),['a','b']);
  const payload=est.estimateItemsPayload({lines:[GOOD], member:false, afterHours:false});
  assert.equal(payload[0].option_level,'good');
  assert.equal(payload[0].unit_price,200);
});

test('existing standard price-book rows remain compatible with option totals',()=>{
  assert.equal(est.normalizeOption('standard'),'standard');
  assert.equal(est.normalizeOption('mystery'),'standard');
  assert.equal(est.totals({lines:[BOOK]}).subtotal,400);
});

test('reopened saved lines keep the charged price and zero quantities are not saved as one',()=>{
  const locked={...BOOK, std:340, locked:true};
  assert.equal(est.priceFor(locked,{member:true, afterHours:true}),340);
  const payload=est.estimateItemsPayload({lines:[{...BOOK, qty:0},{...GOOD, qty:2}], member:false, afterHours:false});
  assert.equal(payload.length,1);
  assert.equal(payload[0].quantity,2);
});

test('schedule board groups Eastern days and filters by technician',()=>{
  const appointments=[
    {id:'1', assigned_to:'blake', scheduled_start:'2026-12-19T14:00:00.000Z'},
    {id:'2', assigned_to:'eric', scheduled_start:'2026-12-19T16:00:00.000Z'},
    {id:'3', assigned_to:'blake', scheduled_start:'2026-12-20T15:00:00.000Z'}
  ];
  assert.equal(schedule.dayKey('2026-12-19T14:00:00.000Z'),'2026-12-19');
  assert.deepEqual(schedule.filterAppointments(appointments,{staffId:'blake', day:'2026-12-19'}).map(a=>a.id),['1']);
  const week=schedule.filterAppointments(appointments,{weekAnchor:'2026-12-19T12:00:00.000Z'});
  assert.equal(week.length,3);
  assert.equal(schedule.weekDays('2026-12-19T12:00:00.000Z')[0],'2026-12-14');
});

test('technician job list prefers today and assigned work',()=>{
  const now=new Date('2026-12-19T18:00:00.000Z');
  const jobs=[
    {id:'j1', technician_id:'blake', appointment_id:'a1', status:'open', created_at:'2026-12-18T12:00:00Z'},
    {id:'j2', technician_id:'eric', appointment_id:'a2', status:'open', created_at:'2026-12-18T12:00:00Z'},
    {id:'j3', technician_id:'blake', appointment_id:'a3', status:'completed', completed_at:'2026-12-01T12:00:00Z'}
  ];
  const appointments=[
    {id:'a1', scheduled_start:'2026-12-19T14:00:00.000Z'},
    {id:'a2', scheduled_start:'2026-12-19T15:00:00.000Z'},
    {id:'a3', scheduled_start:'2026-12-01T15:00:00.000Z'}
  ];
  assert.deepEqual(fieldkit.assignedJobs(jobs, appointments, 'blake', now).map(j=>j.id),['j1']);
  assert.equal(fieldkit.storagePath('j1','before photo.jpg').startsWith('j1/'), true);
  assert.deepEqual(fieldkit.PROGRESS.map(x=>x[0]),['en_route','on_site','completed']);
});

test('field-service SQL is idempotent, staff-only, and documents storage plus grants',()=>{
  const sql=fs.readFileSync(path.join(__dirname,'../docs/ops-field-service.sql'),'utf8');
  for(const needle of [
    'add column if not exists customer_id',
    'ops_save_estimate',
    'ops_approve_estimate',
    'ops_convert_estimate_to_invoice',
    'ops_save_invoice',
    'ops_record_payment',
    'ops_book_customer',
    'ops_reschedule_appointment',
    'ops_tech_progress',
    'ops_save_job_signature',
    'ops_update_dispatch',
    'ops_save_job_notes',
    'p_clear_responder',
    'v_invoice_id',
    'ops_save_dispatch_responder',
    'quickbooks_invoice_id',
    'square_payment_id',
    'nte_amount',
    "bucket_id = 'job-files'",
    'private.is_crm_staff()',
    'revoke all on function public.ops_save_estimate',
    'grant select, insert, update, delete on public.invoice_items to authenticated',
    'grant select, insert, update on public.billing_payments to authenticated'
  ]) assert.ok(sql.includes(needle), needle);
  assert.match(sql,/from public, anon/);
  assert.doesNotMatch(sql,/grant .* to anon/i);
});

function fieldWorkspace(){
  const nodes=new Map();
  const node=s=>{
    if(!nodes.has(s))nodes.set(s,{innerHTML:'',textContent:'',value:'',disabled:false,events:{},classList:{contains:()=>false,add(){},remove(){},toggle(){}},insertAdjacentHTML(){},addEventListener(k,fn){this.events[k]=fn;},querySelectorAll:()=>[]});
    return nodes.get(s);
  };
  const document={querySelector:node,querySelectorAll:()=>[],body:node('body')};
  const window={PP911PriceBook:require('../ops/pricebook.js'), PP911Billing:billing, PP911Schedule:schedule, PP911FieldKit:fieldkit};
  vm.runInNewContext(fs.readFileSync(path.join(__dirname,'../ops/workflows.js'),'utf8'),{window,document,setInterval(){},console});
  const tables={
    customers:[{id:'c1', active:true, first_name:'Pat', last_name:'Lee', phone:'8645550100', email:'pat@example.com'}],
    properties:[{id:'p1', customer_id:'c1', address_line1:'10 Main', city:'Abbeville', postal_code:'29620'}],
    appointments:[{id:'a1', customer_id:'c1', property_id:'p1', assigned_to:'blake', scheduled_start:'2026-12-19T14:00:00.000Z', status:'scheduled', problem_description:'Leak'}],
    work_orders:[{id:'j1', work_order_number:44, customer_id:'c1', property_id:'p1', appointment_id:'a1', technician_id:'blake', status:'open', complaint:'Leak', po_number:'PO-9', store_number:'12', nte_amount:500}],
    invoices:[{id:'i1', invoice_number:7, customer_id:'c1', title:'Service invoice', status:'sent', total:106, amount_paid:0, due_date:'2026-12-30', tax:6}],
    invoice_items:[{id:'li1', invoice_id:'i1', description:'Repair', quantity:1, unit_price:100, line_total:100, sort_order:1}],
    billing_payments:[],
    estimates:[{id:'e1', customer_id:'c1', estimate_number:'EST-1', status:'approved', option_level:'better', total:350}],
    estimate_items:[],
    job_files:[],
    dispatch_tickets:[{id:'d1', ticket_number:3, urgency:'emergency', status:'new', caller_name:'Pat', caller_phone:'8645550100', issue_summary:'Burst pipe', accepted_at:null}],
    dispatch_responders:[{id:'r1', name:'Blake Callaway', phone:'8645550199', priority:1, active:true, receives_after_hours:true}],
    crm_users:[{id:'blake', full_name:'Blake Callaway', role:'technician', active:true, phone:'8645550199'}],
    leads:[], call_sessions:[], price_book_items:[], legacy_import_records:[]
  };
  const sb={
    auth:{getUser:async()=>({data:{user:{id:'owner'}}})},
    from(table){
      const query={select(){return this;},eq(){return this;},order(){return this;},async range(a,b){
        if(table==='price_book_items')return {data:[]};
        return {data:(tables[table]||[]).slice(a,b+1)};
      }};
      return query;
    }
  };
  return {workspace:window.PP911Operations.create(sb), node};
}

test('office UI exposes customer detail, calendar booking, itemized invoices, dispatch actions, field jobs, and staff',async()=>{
  const {workspace,node}=fieldWorkspace();
  await workspace.refresh();
  assert.match(node('#customersTable').innerHTML,/Open customer/);
  assert.match(node('#scheduleTable').innerHTML,/Book appointment|Update appointment/);
  assert.match(node('#invoicesTable').innerHTML,/Record payment/);
  assert.match(node('#invoicesTable').innerHTML,/Print/);
  assert.match(node('#dispatchTable').innerHTML,/Acknowledge/);
  assert.match(node('#respondersTable').innerHTML,/Blake Callaway/);
  assert.match(node('#jobsTable').innerHTML,/PO PO-9/);
  assert.match(node('#jobsTable').innerHTML,/NTE \$500.00/);
  assert.match(node('#fieldBoard').innerHTML,/En Route/);
  assert.match(node('#fieldBoard').innerHTML,/Save signature/);
  assert.match(node('#staffTable').innerHTML,/Staff management is limited to owners and admins|Blake Callaway/);
});

test('index, service worker, and CSP-safe scripts include the new field-service assets',()=>{
  const html=fs.readFileSync(path.join(__dirname,'../ops/index.html'),'utf8');
  const sw=fs.readFileSync(path.join(__dirname,'../ops/sw.js'),'utf8');
  for(const asset of ['/ops/billing.js','/ops/schedule.js','/ops/fieldkit.js']){
    assert.ok(html.includes(asset), asset);
    assert.ok(sw.includes(asset), asset);
  }
  assert.match(html,/data-view="field"/);
  assert.match(html,/data-view="staff"/);
  assert.match(html,/id="customerDetail"/);
  assert.match(html,/id="scheduleBoard"/);
});
