/* billing.js — invoice totals, payment status, and printable invoice sheets. */
(function(root){
'use strict';
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const num=v=>{const n=Number(v);return Number.isFinite(n)?n:0;};
const round2=n=>Math.round((n+Number.EPSILON)*100)/100;
const money=v=>num(v).toLocaleString('en-US',{style:'currency',currency:'USD'});
const METHODS=[['cash','Cash'],['check','Check'],['card','Card'],['square','Square'],['quickbooks','QuickBooks'],['other','Other']];
const STATUSES=['draft','sent','partial','paid','void'];

function lineTotal(line){return round2(num(line.quantity)*num(line.unit_price));}

function totals(invoice){
  const items=invoice.items||invoice.lines||[];
  const subtotal=round2(items.reduce((sum,line)=>sum+lineTotal(line),0));
  const tax=round2(Math.max(0,num(invoice.tax)));
  const total=round2(subtotal+tax);
  const paid=round2(Math.max(0,num(invoice.amount_paid)));
  return {subtotal,tax,total,paid,balance:round2(Math.max(0,total-paid))};
}

function statusFromPayments(invoice, payments){
  if(invoice.status==='void')return 'void';
  const paid=round2((payments||[]).reduce((sum,p)=>sum+num(p.amount),0));
  const total=round2(num(invoice.total));
  if(paid<=0)return invoice.status==='draft'?'draft':'sent';
  if(paid+0.001<total)return 'partial';
  return 'paid';
}

function displayStatus(status){
  if(status==='partially_paid')return 'partial';
  return status||'draft';
}

function sheetHTML(invoice, extras){
  extras=extras||{};
  const t=totals({...invoice, items:invoice.items||extras.items||[]});
  const items=invoice.items||extras.items||[];
  const rows=items.map(l=>`<tr>
      <td>${esc(l.description)}${l.sku?`<div class="sheet-code">${esc(l.sku)}</div>`:''}</td>
      <td class="right">${esc(num(l.quantity))}</td>
      <td class="right">${money(l.unit_price)}</td>
      <td class="right">${money(l.line_total!=null?l.line_total:lineTotal(l))}</td>
    </tr>`).join('');
  const payments=(extras.payments||[]).map(p=>`<div><span>${esc(p.payment_method||'payment')} ${esc(p.reference||'')}</span><span>${money(p.amount)}</span></div>`).join('');
  return `<div class="sheet">
  <div class="sheet-head">
    <div>
      <strong>Plumbing Paramedic 911</strong>
      <div>Eric Callaway, SC Master Plumber</div>
      <div>13 Callaway Dr</div>
      <div>Abbeville, SC 29620</div>
      <div>(864) 446-8911 · plumbingparamedic911.com</div>
    </div>
    <div class="right">
      <strong>Invoice</strong>
      <div>#${esc(invoice.invoice_number||'')}</div>
      <div>${esc(displayStatus(invoice.status))}</div>
      ${invoice.due_date?`<div>Due ${esc(invoice.due_date)}</div>`:''}
    </div>
  </div>
  <div class="sheet-parties">
    <div>
      <strong>Bill to</strong>
      <div>${esc(extras.customerName||'Customer')}</div>
      ${extras.address?`<div>${esc(extras.address)}</div>`:''}
      ${extras.phone?`<div>${esc(extras.phone)}</div>`:''}
    </div>
    <div class="right">
      ${invoice.title?`<strong>${esc(invoice.title)}</strong>`:''}
      ${invoice.quickbooks_invoice_id?`<div>QuickBooks ${esc(invoice.quickbooks_invoice_id)}</div>`:''}
      ${invoice.square_invoice_id?`<div>Square ${esc(invoice.square_invoice_id)}</div>`:''}
    </div>
  </div>
  <table class="sheet-lines">
    <thead><tr><th>Description</th><th class="right">Qty</th><th class="right">Rate</th><th class="right">Amount</th></tr></thead>
    <tbody>${rows||'<tr><td colspan="4">No line items.</td></tr>'}</tbody>
  </table>
  <div class="sheet-totals">
    <div><span>Subtotal</span><span>${money(t.subtotal)}</span></div>
    ${t.tax>0?`<div><span>Tax</span><span>${money(t.tax)}</span></div>`:''}
    <div class="grand"><span>Total</span><span>${money(t.total)}</span></div>
    <div><span>Paid</span><span>${money(t.paid)}</span></div>
    <div><span>Balance</span><span>${money(t.balance)}</span></div>
  </div>
  ${payments?`<div class="sheet-notes"><strong>Payments</strong>${payments}</div>`:''}
  ${invoice.billing_notes?`<div class="sheet-notes"><strong>Notes</strong><div>${esc(invoice.billing_notes)}</div></div>`:''}
  <div class="sheet-foot">Plumbing Paramedic 911 · (864) 446-8911 · plumbingparamedic911.com</div>
</div>`;
}

const api={esc,round2,money,METHODS,STATUSES,lineTotal,totals,statusFromPayments,displayStatus,sheetHTML};
if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.PP911Billing=api;
})(typeof window==='undefined'?globalThis:window);
