-- PP911 Operations field-service upgrade.
-- Apply this file to Supabase project wuwgvtjktppjueiykcww BEFORE deploying the matching /ops/ UI.
-- Idempotent: safe to re-run. Does not drop customer data.
-- All new RPCs are SECURITY INVOKER, require active CRM staff, and keep existing RLS.
-- Anonymous callers cannot execute them. No anonymous table access is granted.

begin;

-- ---------------------------------------------------------------------------
-- Columns
-- ---------------------------------------------------------------------------

alter table public.estimates alter column work_order_id drop not null;
alter table public.estimates add column if not exists customer_id uuid references public.customers(id);
alter table public.estimates add column if not exists property_id uuid references public.properties(id);
alter table public.estimates add column if not exists title text;
alter table public.estimates add column if not exists option_level text not null default 'standard';
alter table public.estimates add column if not exists approved_option_level text;
alter table public.estimates add column if not exists approved_signature_path text;
alter table public.estimates add column if not exists notes text;
alter table public.estimates add column if not exists member boolean not null default false;
alter table public.estimates add column if not exists after_hours boolean not null default false;
alter table public.estimates add column if not exists tax_rate numeric not null default 0;
alter table public.estimates add column if not exists manual_discount numeric not null default 0;
alter table public.estimates add column if not exists deposit_percent numeric not null default 0;
alter table public.estimates add column if not exists estimate_number text;
alter table public.estimates add column if not exists organization_id uuid references public.organizations(id);

alter table public.estimate_items add column if not exists option_level text not null default 'standard';
alter table public.estimate_items add column if not exists taxable boolean not null default true;
alter table public.estimate_items add column if not exists sku text;
alter table public.estimate_items add column if not exists unit text;
alter table public.estimate_items add column if not exists kind text not null default 'service';

alter table public.invoices add column if not exists estimate_id uuid references public.estimates(id);
alter table public.invoices add column if not exists quickbooks_invoice_id text;
alter table public.invoices add column if not exists square_invoice_id text;
alter table public.invoices add column if not exists quickbooks_synced_at timestamptz;
alter table public.invoices add column if not exists square_synced_at timestamptz;

alter table public.invoice_items add column if not exists taxable boolean not null default true;
alter table public.invoice_items add column if not exists sku text;
alter table public.invoice_items add column if not exists price_book_item_id uuid references public.price_book_items(id) on delete set null;
alter table public.invoice_items add column if not exists estimate_item_id uuid references public.estimate_items(id) on delete set null;

alter table public.billing_payments add column if not exists square_payment_id text;
alter table public.billing_payments add column if not exists quickbooks_payment_id text;
alter table public.billing_payments add column if not exists square_synced_at timestamptz;
alter table public.billing_payments add column if not exists quickbooks_synced_at timestamptz;

alter table public.customers add column if not exists quickbooks_customer_id text;
alter table public.customers add column if not exists square_customer_id text;
alter table public.customers add column if not exists quickbooks_synced_at timestamptz;
alter table public.customers add column if not exists square_synced_at timestamptz;

alter table public.work_orders add column if not exists po_number text;
alter table public.work_orders add column if not exists store_number text;
alter table public.work_orders add column if not exists nte_amount numeric;
alter table public.work_orders add column if not exists commercial_ticket_number text;

alter table public.price_book_items add column if not exists option_level text not null default 'standard';

-- Backfill estimate customer/property from the linked job when those columns are empty.
update public.estimates e
set customer_id = coalesce(e.customer_id, w.customer_id),
    property_id = coalesce(e.property_id, w.property_id),
    organization_id = coalesce(e.organization_id, w.organization_id)
from public.work_orders w
where e.work_order_id = w.id
  and (e.customer_id is null or e.property_id is null or e.organization_id is null);

-- ---------------------------------------------------------------------------
-- Constraints
-- ---------------------------------------------------------------------------

alter table public.estimates drop constraint if exists estimates_option_level_check;
alter table public.estimates add constraint estimates_option_level_check
  check (option_level in ('standard','good','better','best','addon'));

alter table public.estimates drop constraint if exists estimates_approved_option_level_check;
alter table public.estimates add constraint estimates_approved_option_level_check
  check (approved_option_level is null or approved_option_level in ('standard','good','better','best','addon'));

alter table public.estimate_items drop constraint if exists estimate_items_option_level_check;
alter table public.estimate_items add constraint estimate_items_option_level_check
  check (option_level in ('standard','good','better','best','addon'));

alter table public.estimate_items drop constraint if exists estimate_items_kind_check;
alter table public.estimate_items add constraint estimate_items_kind_check
  check (kind in ('service','fee','custom','calculator'));

alter table public.invoices drop constraint if exists invoices_status_check;
alter table public.invoices add constraint invoices_status_check
  check (status in ('draft','sent','partial','partially_paid','paid','overdue','void'));

alter table public.work_orders drop constraint if exists work_orders_nte_amount_check;
alter table public.work_orders add constraint work_orders_nte_amount_check
  check (nte_amount is null or nte_amount >= 0);

alter table public.billing_payments drop constraint if exists billing_payments_amount_check;
alter table public.billing_payments add constraint billing_payments_amount_check
  check (amount > 0);

alter table public.billing_payments drop constraint if exists billing_payments_method_check;
alter table public.billing_payments add constraint billing_payments_method_check
  check (payment_method is null or payment_method in ('cash','check','card','square','quickbooks','other'));

create unique index if not exists estimates_estimate_number_key
  on public.estimates (estimate_number) where estimate_number is not null;
create index if not exists estimates_customer_id_idx on public.estimates (customer_id);
create index if not exists estimates_work_order_id_idx on public.estimates (work_order_id);
create index if not exists invoices_estimate_id_idx on public.invoices (estimate_id);
create index if not exists invoice_items_invoice_id_idx on public.invoice_items (invoice_id);
create index if not exists billing_payments_invoice_id_idx on public.billing_payments (invoice_id);
create index if not exists job_files_work_order_id_idx on public.job_files (work_order_id);

-- ---------------------------------------------------------------------------
-- Grants. RLS remains staff-only. No DELETE on invoices or payments.
-- ---------------------------------------------------------------------------

grant select, insert, update on public.invoices to authenticated;
grant select, insert, update, delete on public.invoice_items to authenticated;
grant select, insert, update on public.billing_payments to authenticated;
grant select, insert, update, delete on public.estimates to authenticated;
grant select, insert, update, delete on public.estimate_items to authenticated;
grant select, insert, update, delete on public.job_files to authenticated;
grant select, update on public.dispatch_tickets to authenticated;
grant select, insert, update on public.dispatch_responders to authenticated;
grant usage on sequence public.invoices_invoice_number_seq to authenticated;

revoke all on public.invoices from anon;
revoke all on public.invoice_items from anon, public;
revoke all on public.billing_payments from anon, public;
revoke all on public.estimates from anon;
revoke all on public.estimate_items from anon;
revoke all on public.job_files from anon;
revoke all on public.dispatch_tickets from anon;
revoke all on public.dispatch_responders from anon, public;

-- Existing staff policies already cover these tables. Recreate invoice_items and
-- billing_payments policies so a fresh apply still has staff-only access.
alter table public.invoice_items enable row level security;
alter table public.billing_payments enable row level security;
alter table public.estimates enable row level security;
alter table public.estimate_items enable row level security;
alter table public.job_files enable row level security;
alter table public.dispatch_tickets enable row level security;
alter table public.dispatch_responders enable row level security;

drop policy if exists "staff manage invoice_items" on public.invoice_items;
create policy "staff manage invoice_items" on public.invoice_items
  for all to authenticated
  using ((select private.is_crm_staff()))
  with check ((select private.is_crm_staff()));

drop policy if exists "staff manage billing_payments" on public.billing_payments;
create policy "staff manage billing_payments" on public.billing_payments
  for all to authenticated
  using ((select private.is_crm_staff()))
  with check ((select private.is_crm_staff()));

drop policy if exists "staff manage dispatch_responders" on public.dispatch_responders;
create policy "staff manage dispatch_responders" on public.dispatch_responders
  for all to authenticated
  using ((select private.is_crm_staff()))
  with check ((select private.is_crm_staff()));

-- ---------------------------------------------------------------------------
-- Storage bucket for job photos and signatures
-- ---------------------------------------------------------------------------

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'job-files',
  'job-files',
  false,
  10485760,
  array['image/jpeg','image/png','image/webp','image/heic','image/heif']
)
on conflict (id) do update
set public = excluded.public,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "CRM staff read job files storage" on storage.objects;
create policy "CRM staff read job files storage" on storage.objects
  for select to authenticated
  using (bucket_id = 'job-files' and (select private.is_crm_staff()));

drop policy if exists "CRM staff upload job files storage" on storage.objects;
create policy "CRM staff upload job files storage" on storage.objects
  for insert to authenticated
  with check (bucket_id = 'job-files' and (select private.is_crm_staff()));

drop policy if exists "CRM staff update job files storage" on storage.objects;
create policy "CRM staff update job files storage" on storage.objects
  for update to authenticated
  using (bucket_id = 'job-files' and (select private.is_crm_staff()))
  with check (bucket_id = 'job-files' and (select private.is_crm_staff()));

drop policy if exists "CRM staff delete job files storage" on storage.objects;
create policy "CRM staff delete job files storage" on storage.objects
  for delete to authenticated
  using (bucket_id = 'job-files' and (select private.is_crm_staff()));

-- ---------------------------------------------------------------------------
-- Helpers
-- ---------------------------------------------------------------------------

create or replace function public.ops_require_staff()
returns void language plpgsql security invoker set search_path = '' as $$
begin
  if not private.is_crm_staff() then raise exception 'Staff access required'; end if;
end $$;

create or replace function public.ops_invoice_balance_status(p_invoice_id uuid)
returns void language plpgsql security invoker set search_path = '' as $$
declare inv public.invoices%rowtype; paid numeric;
begin
  perform public.ops_require_staff();
  select * into inv from public.invoices where id=p_invoice_id for update;
  if not found then raise exception 'Invoice not found'; end if;
  if inv.status = 'void' then return; end if;
  select coalesce(sum(amount),0) into paid from public.billing_payments where invoice_id=inv.id;
  update public.invoices set
    amount_paid = round(paid,2),
    status = case
      when round(paid,2) <= 0 and inv.status = 'draft' then 'draft'
      when round(paid,2) <= 0 then 'sent'
      when round(paid,2) + 0.001 < inv.total then 'partial'
      else 'paid'
    end,
    paid_at = case when round(paid,2) + 0.001 >= inv.total and inv.total > 0 then coalesce(paid_at, now()) else null end,
    updated_at = now()
  where id=inv.id;
end $$;

create or replace function public.ops_recalc_invoice(p_invoice_id uuid)
returns void language plpgsql security invoker set search_path = '' as $$
declare line_subtotal numeric; stored_tax numeric;
begin
  perform public.ops_require_staff();
  select coalesce(sum(public.invoice_items.line_total),0) into line_subtotal
  from public.invoice_items where public.invoice_items.invoice_id=p_invoice_id;
  select coalesce(public.invoices.tax,0) into stored_tax from public.invoices where public.invoices.id=p_invoice_id;
  update public.invoices set subtotal=round(line_subtotal,2), total=round(line_subtotal,2)+round(stored_tax,2), updated_at=now()
  where public.invoices.id=p_invoice_id;
  perform public.ops_invoice_balance_status(p_invoice_id);
end $$;

-- ---------------------------------------------------------------------------
-- Estimates
-- ---------------------------------------------------------------------------

create or replace function public.ops_save_estimate(
  p_estimate_id uuid,
  p_customer_id uuid,
  p_property_id uuid,
  p_work_order_id uuid,
  p_title text,
  p_option_level text,
  p_member boolean,
  p_after_hours boolean,
  p_tax_rate numeric,
  p_manual_discount numeric,
  p_deposit_percent numeric,
  p_notes text,
  p_subtotal numeric,
  p_tax numeric,
  p_total numeric,
  p_items jsonb
) returns uuid language plpgsql security invoker set search_path = '' as $$
declare
  est_id uuid; job public.work_orders%rowtype; item jsonb; idx integer := 0;
  customer uuid; property uuid; org uuid; number text;
begin
  perform public.ops_require_staff();
  if p_customer_id is null then raise exception 'Choose a customer before saving an estimate'; end if;
  perform 1 from public.customers where id=p_customer_id;
  if not found then raise exception 'Customer not found'; end if;
  customer := p_customer_id;
  property := p_property_id;
  if p_work_order_id is not null then
    select * into job from public.work_orders where id=p_work_order_id;
    if not found then raise exception 'Work order not found'; end if;
    if job.customer_id <> customer then raise exception 'Work order does not belong to that customer'; end if;
    property := coalesce(property, job.property_id);
    org := job.organization_id;
  end if;
  if property is not null then
    perform 1 from public.properties where id=property and customer_id=customer;
    if not found then raise exception 'Property does not belong to that customer'; end if;
  end if;
  if p_option_level is null or p_option_level not in ('standard','good','better','best','addon') then
    raise exception 'Choose a valid estimate option';
  end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) < 1 then
    raise exception 'Add at least one estimate line';
  end if;
  if p_subtotal is null or p_tax is null or p_total is null or p_subtotal < 0 or p_tax < 0 or p_total < 0 then
    raise exception 'Estimate totals must be valid nonnegative amounts';
  end if;
  if p_estimate_id is null then
    number := 'EST-' || to_char(now() at time zone 'America/New_York', 'YYYYMMDD-HH24MISS') || '-' || substr(replace(gen_random_uuid()::text,'-',''),1,4);
    insert into public.estimates(
      customer_id, property_id, work_order_id, title, status, option_level, member, after_hours,
      tax_rate, manual_discount, deposit_percent, notes, customer_notes, subtotal, tax, total,
      estimate_number, organization_id
    ) values (
      customer, property, p_work_order_id, nullif(trim(p_title),''), 'draft', p_option_level,
      coalesce(p_member,false), coalesce(p_after_hours,false), coalesce(p_tax_rate,0),
      coalesce(p_manual_discount,0), coalesce(p_deposit_percent,0), p_notes, p_notes,
      round(p_subtotal,2), round(p_tax,2), round(p_total,2), number, org
    ) returning id into est_id;
  else
    update public.estimates set
      customer_id=customer, property_id=property, work_order_id=p_work_order_id,
      title=nullif(trim(p_title),''), option_level=p_option_level,
      member=coalesce(p_member,false), after_hours=coalesce(p_after_hours,false),
      tax_rate=coalesce(p_tax_rate,0), manual_discount=coalesce(p_manual_discount,0),
      deposit_percent=coalesce(p_deposit_percent,0), notes=p_notes, customer_notes=p_notes,
      subtotal=round(p_subtotal,2), tax=round(p_tax,2), total=round(p_total,2),
      status=case when status='approved' then status else 'draft' end
    where id=p_estimate_id and status not in ('approved','declined','expired')
    returning id into est_id;
    if est_id is null then raise exception 'That estimate cannot be edited'; end if;
    delete from public.estimate_items where estimate_id=est_id;
  end if;
  for item in select value from jsonb_array_elements(p_items)
  loop
    idx := idx + 1;
    if nullif(trim(item->>'description'),'') is null then raise exception 'Each estimate line needs a description'; end if;
    insert into public.estimate_items(
      estimate_id, price_book_item_id, description, quantity, unit_price, line_total, sort_order,
      option_level, taxable, sku, unit, kind
    ) values (
      est_id,
      nullif(item->>'price_book_item_id','')::uuid,
      trim(item->>'description'),
      greatest(coalesce((item->>'quantity')::numeric,1), 0.01),
      greatest(coalesce((item->>'unit_price')::numeric,0), 0),
      round(coalesce((item->>'line_total')::numeric,0),2),
      idx,
      coalesce(nullif(item->>'option_level',''),'standard'),
      coalesce((item->>'taxable')::boolean, true),
      nullif(item->>'sku',''),
      nullif(item->>'unit',''),
      coalesce(nullif(item->>'kind',''),'service')
    );
  end loop;
  return est_id;
end $$;

create or replace function public.ops_approve_estimate(
  p_estimate_id uuid,
  p_option_level text,
  p_signature_path text,
  p_subtotal numeric,
  p_tax numeric,
  p_total numeric
) returns void language plpgsql security invoker set search_path = '' as $$
declare est public.estimates%rowtype;
begin
  perform public.ops_require_staff();
  select * into est from public.estimates where id=p_estimate_id for update;
  if not found then raise exception 'Estimate not found'; end if;
  if est.status in ('declined','expired') then raise exception 'That estimate cannot be approved'; end if;
  if p_option_level is null or p_option_level not in ('standard','good','better','best','addon') then
    raise exception 'Choose the approved option';
  end if;
  update public.estimates set
    status='approved',
    approved_option_level=p_option_level,
    approved_at=coalesce(approved_at, now()),
    approved_signature_path=coalesce(nullif(trim(p_signature_path),''), approved_signature_path),
    option_level=p_option_level,
    subtotal=round(coalesce(p_subtotal, subtotal),2),
    tax=round(coalesce(p_tax, tax),2),
    total=round(coalesce(p_total, total),2)
  where id=est.id;
  if est.work_order_id is not null then
    update public.work_orders set status=case when status in ('open','diagnosing','quoted') then 'approved' else status end
    where id=est.work_order_id;
  end if;
end $$;

create or replace function public.ops_convert_estimate_to_invoice(p_estimate_id uuid, p_due date)
returns uuid language plpgsql security invoker set search_path = '' as $$
declare
  est public.estimates%rowtype; v_invoice_id uuid; item public.estimate_items%rowtype;
  approved text; job public.work_orders%rowtype; idx integer := 0;
  customer uuid; property uuid; appt uuid; org uuid;
begin
  perform public.ops_require_staff();
  select * into est from public.estimates where id=p_estimate_id for update;
  if not found then raise exception 'Estimate not found'; end if;
  if est.status <> 'approved' then raise exception 'Approve the estimate before converting it to an invoice'; end if;
  select id into v_invoice_id from public.invoices where estimate_id=est.id and status<>'void' order by created_at limit 1;
  if v_invoice_id is not null then return v_invoice_id; end if;
  if est.work_order_id is not null then
    select id into v_invoice_id from public.invoices where work_order_id=est.work_order_id and status<>'void' order by created_at limit 1;
    if v_invoice_id is not null then
      if (select status from public.invoices where id=v_invoice_id) <> 'draft'
         or (select estimate_id from public.invoices where id=v_invoice_id) is not null then
        raise exception 'This job already has an invoice. Open that invoice instead of converting again';
      end if;
      delete from public.invoice_items where public.invoice_items.invoice_id=v_invoice_id;
      update public.invoices set estimate_id=est.id, title=coalesce(nullif(trim(est.title),''), title),
        subtotal=est.subtotal, tax=est.tax, total=est.total, billing_notes=coalesce(est.notes, billing_notes)
      where id=v_invoice_id;
    end if;
  end if;
  approved := coalesce(est.approved_option_level, est.option_level, 'standard');
  if est.customer_id is null and est.work_order_id is null then
    raise exception 'Estimate is missing a customer';
  end if;
  customer := est.customer_id; property := est.property_id; org := est.organization_id;
  if est.work_order_id is not null then
    select * into job from public.work_orders where id=est.work_order_id;
    if found then
      customer := coalesce(customer, job.customer_id);
      property := coalesce(property, job.property_id);
      appt := job.appointment_id;
      org := coalesce(org, job.organization_id);
    end if;
  end if;
  if customer is null then raise exception 'Estimate is missing a customer'; end if;
  if v_invoice_id is null then
    insert into public.invoices(
      customer_id, property_id, appointment_id, work_order_id, estimate_id, title, status,
      subtotal, tax, total, due_date, billing_notes, organization_id
    ) values (
      customer, property, appt, est.work_order_id, est.id,
      coalesce(nullif(trim(est.title),''), 'Service invoice'),
      'draft',
      est.subtotal, est.tax, est.total, p_due, est.notes, org
    ) returning id into v_invoice_id;
  end if;
  for item in
    select * from public.estimate_items
    where estimate_id=est.id
      and (option_level in ('standard','addon') or option_level=approved)
    order by sort_order, id
  loop
    idx := idx + 1;
    insert into public.invoice_items(
      invoice_id, description, quantity, unit_price, line_total, sort_order, taxable, sku,
      price_book_item_id, estimate_item_id
    ) values (
      v_invoice_id, item.description, item.quantity, item.unit_price,
      coalesce(item.line_total, round(item.quantity*item.unit_price,2)),
      idx, item.taxable, item.sku, item.price_book_item_id, item.id
    );
  end loop;
  if idx = 0 then
    insert into public.invoice_items(invoice_id, description, quantity, unit_price, line_total, sort_order)
    values (v_invoice_id, coalesce(est.title, 'Approved estimate'), 1, est.subtotal, est.subtotal, 1);
    idx := 1;
  end if;
  if coalesce(est.manual_discount,0) > 0 then
    idx := idx + 1;
    insert into public.invoice_items(invoice_id, description, quantity, unit_price, line_total, sort_order, taxable)
    values (v_invoice_id, 'Approved estimate discount', 1, -round(est.manual_discount,2), -round(est.manual_discount,2), idx, false);
  end if;
  perform public.ops_recalc_invoice(v_invoice_id);
  update public.invoices set tax=est.tax, total=round(subtotal,2)+round(est.tax,2) where id=v_invoice_id;
  return v_invoice_id;
end $$;

-- ---------------------------------------------------------------------------
-- Invoices and payments
-- ---------------------------------------------------------------------------

create or replace function public.ops_save_invoice(
  p_invoice_id uuid,
  p_customer_id uuid,
  p_property_id uuid,
  p_work_order_id uuid,
  p_title text,
  p_tax numeric,
  p_due date,
  p_notes text,
  p_items jsonb
) returns uuid language plpgsql security invoker set search_path = '' as $$
declare
  inv public.invoices%rowtype; v_invoice_id uuid; item jsonb; idx integer := 0;
  job public.work_orders%rowtype; customer uuid; property uuid; org uuid; appt uuid;
begin
  perform public.ops_require_staff();
  if p_invoice_id is not null then
    select * into inv from public.invoices where id=p_invoice_id for update;
    if not found then raise exception 'Invoice not found'; end if;
    if inv.status in ('paid','void') then raise exception 'Paid or void invoices cannot be edited'; end if;
    customer := inv.customer_id; property := inv.property_id; org := inv.organization_id;
    v_invoice_id := inv.id;
  else
    customer := p_customer_id;
    property := p_property_id;
    if p_work_order_id is not null then
      select * into job from public.work_orders where id=p_work_order_id;
      if not found or job.status='cancelled' then raise exception 'Active job not found'; end if;
      customer := coalesce(customer, job.customer_id);
      property := coalesce(property, job.property_id);
      org := job.organization_id;
      appt := job.appointment_id;
    end if;
    if customer is null then raise exception 'Choose a customer for the invoice'; end if;
    insert into public.invoices(customer_id, property_id, appointment_id, work_order_id, title, tax, due_date, billing_notes, organization_id)
    values (customer, property, appt, p_work_order_id, coalesce(nullif(trim(p_title),''),'Service invoice'),
            round(coalesce(p_tax,0),2), p_due, p_notes, org)
    returning id into v_invoice_id;
  end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array' or jsonb_array_length(p_items) < 1 then
    raise exception 'Add at least one invoice line';
  end if;
  delete from public.invoice_items where public.invoice_items.invoice_id=v_invoice_id;
  for item in select value from jsonb_array_elements(p_items)
  loop
    idx := idx + 1;
    if nullif(trim(item->>'description'),'') is null then raise exception 'Each invoice line needs a description'; end if;
    insert into public.invoice_items(invoice_id, description, quantity, unit_price, line_total, sort_order, taxable, sku, price_book_item_id)
    values (
      v_invoice_id,
      trim(item->>'description'),
      greatest(coalesce((item->>'quantity')::numeric,1), 0.01),
      coalesce((item->>'unit_price')::numeric,0),
      round(coalesce((item->>'line_total')::numeric, coalesce((item->>'quantity')::numeric,1)*coalesce((item->>'unit_price')::numeric,0)),2),
      idx,
      coalesce((item->>'taxable')::boolean, true),
      nullif(item->>'sku',''),
      nullif(item->>'price_book_item_id','')::uuid
    );
  end loop;
  update public.invoices set
    title=coalesce(nullif(trim(p_title),''), title),
    tax=round(coalesce(p_tax, public.invoices.tax),2),
    due_date=coalesce(p_due, due_date),
    billing_notes=coalesce(p_notes, billing_notes),
    property_id=coalesce(p_property_id, property_id)
  where id=v_invoice_id;
  perform public.ops_recalc_invoice(v_invoice_id);
  return v_invoice_id;
end $$;

create or replace function public.ops_mark_invoice_sent(p_invoice_id uuid)
returns void language plpgsql security invoker set search_path = '' as $$
declare inv public.invoices%rowtype;
begin
  perform public.ops_require_staff();
  select * into inv from public.invoices where id=p_invoice_id for update;
  if not found then raise exception 'Invoice not found'; end if;
  if inv.status='void' then raise exception 'A void invoice cannot be marked sent'; end if;
  update public.invoices set status=case when status='draft' then 'sent' else status end,
    sent_at=coalesce(sent_at, now()), updated_at=now()
  where id=inv.id;
end $$;

create or replace function public.ops_record_payment(
  p_invoice_id uuid,
  p_amount numeric,
  p_method text,
  p_reference text,
  p_notes text,
  p_paid_at timestamptz
) returns uuid language plpgsql security invoker set search_path = '' as $$
declare inv public.invoices%rowtype; payment_id uuid; remaining numeric;
begin
  perform public.ops_require_staff();
  select * into inv from public.invoices where id=p_invoice_id for update;
  if not found then raise exception 'Invoice not found'; end if;
  if inv.status='void' then raise exception 'A void invoice cannot take a payment'; end if;
  if p_amount is null or p_amount <= 0 or p_amount > 1000000 then raise exception 'Enter a payment amount greater than zero'; end if;
  if p_method is null or p_method not in ('cash','check','card','square','quickbooks','other') then
    raise exception 'Choose cash, check, card, Square, or QuickBooks';
  end if;
  remaining := round(inv.total - coalesce(inv.amount_paid,0), 2);
  if p_amount > remaining + 0.009 then raise exception 'Payment exceeds the remaining balance'; end if;
  insert into public.billing_payments(invoice_id, amount, payment_method, reference, notes, paid_at)
  values (inv.id, round(p_amount,2), p_method, nullif(trim(p_reference),''), nullif(trim(p_notes),''), coalesce(p_paid_at, now()))
  returning id into payment_id;
  if inv.status='draft' then
    update public.invoices set status='sent', sent_at=coalesce(sent_at, now()) where id=inv.id;
  end if;
  perform public.ops_invoice_balance_status(inv.id);
  return payment_id;
end $$;

create or replace function public.ops_void_invoice(p_invoice_id uuid)
returns void language plpgsql security invoker set search_path = '' as $$
declare inv public.invoices%rowtype;
begin
  perform public.ops_require_staff();
  select * into inv from public.invoices where id=p_invoice_id for update;
  if not found then raise exception 'Invoice not found'; end if;
  if inv.status='paid' then raise exception 'A paid invoice cannot be voided'; end if;
  update public.invoices set status='void', updated_at=now() where id=inv.id;
end $$;

-- Keep the original draft-invoice RPC working, and write a matching line item.
create or replace function public.ops_draft_invoice(p_work_order_id uuid,p_title text,p_subtotal numeric,p_tax numeric,p_due date)
returns uuid language plpgsql security invoker set search_path = '' as $$
declare j public.work_orders%rowtype; invoice_id uuid;
begin
  if not private.is_crm_staff() then raise exception 'Staff access required'; end if;
  select * into j from public.work_orders where id=p_work_order_id for update;
  if not found or j.status='cancelled' then raise exception 'Active job not found'; end if;
  select id into invoice_id from public.invoices where work_order_id=j.id and status<>'void' order by created_at limit 1;
  if invoice_id is not null then return invoice_id; end if;
  if nullif(trim(p_title),'') is null or p_subtotal is null or p_tax is null or p_subtotal<0 or p_tax<0 or p_subtotal>1000000 or p_tax>1000000 then raise exception 'Enter a title and valid nonnegative amounts'; end if;
  insert into public.invoices(customer_id,property_id,appointment_id,work_order_id,title,subtotal,tax,total,due_date,organization_id)
  values(j.customer_id,j.property_id,j.appointment_id,j.id,trim(p_title),round(p_subtotal,2),round(p_tax,2),round(p_subtotal,2)+round(p_tax,2),p_due,j.organization_id) returning id into invoice_id;
  insert into public.invoice_items(invoice_id, description, quantity, unit_price, line_total, sort_order, taxable)
  values (invoice_id, trim(p_title), 1, round(p_subtotal,2), round(p_subtotal,2), 1, true);
  return invoice_id;
end $$;

-- ---------------------------------------------------------------------------
-- Scheduling, customer booking, technician progress
-- ---------------------------------------------------------------------------

create or replace function public.ops_book_customer(
  p_customer_id uuid, p_property_id uuid, p_start timestamptz, p_minutes integer,
  p_address text, p_city text, p_postal text, p_staff_id uuid, p_summary text,
  p_po_number text, p_store_number text, p_nte_amount numeric, p_commercial_ticket text
) returns jsonb language plpgsql security invoker set search_path = '' as $$
declare c public.customers%rowtype; p public.properties%rowtype;
  a public.appointments%rowtype; j public.work_orders%rowtype;
begin
  perform public.ops_require_staff();
  select * into c from public.customers where id=p_customer_id;
  if not found or c.active is not true then raise exception 'Choose an active customer'; end if;
  if p_start is null or p_start<now()-interval '5 minutes' or p_start>now()+interval '2 years' then raise exception 'Choose a future appointment time'; end if;
  if p_minutes is null or p_minutes<15 or p_minutes>480 then raise exception 'Duration must be 15 to 480 minutes'; end if;
  if nullif(trim(p_summary),'') is null then raise exception 'Issue summary is required'; end if;
  if p_staff_id is not null then
    perform 1 from public.crm_users where id=p_staff_id and active;
    if not found then raise exception 'Choose an active staff member'; end if;
    if exists(select 1 from public.appointments where assigned_to=p_staff_id and status not in ('cancelled','no_show','completed') and scheduled_start<p_start+make_interval(mins=>p_minutes) and coalesce(scheduled_end,scheduled_start+interval '1 hour')>p_start) then raise exception 'This staff member already has an overlapping appointment'; end if;
  end if;
  if p_property_id is not null then
    select * into p from public.properties where id=p_property_id and customer_id=c.id;
    if not found then raise exception 'Choose a property that belongs to this customer'; end if;
  else
    if nullif(trim(p_address),'') is null or nullif(trim(p_city),'') is null then raise exception 'Address and city are required'; end if;
    select * into p from public.properties where customer_id=c.id and lower(trim(address_line1))=lower(trim(p_address)) and lower(trim(city))=lower(trim(p_city)) and state='SC' order by created_at limit 1;
    if not found then
      insert into public.properties(customer_id,address_line1,city,state,postal_code,organization_id)
      values(c.id,trim(p_address),trim(p_city),'SC',nullif(trim(p_postal),''),c.organization_id) returning * into p;
    end if;
  end if;
  insert into public.appointments(customer_id,property_id,assigned_to,scheduled_start,scheduled_end,problem_description,organization_id)
  values(c.id,p.id,p_staff_id,p_start,p_start+make_interval(mins=>p_minutes),trim(p_summary),c.organization_id) returning * into a;
  insert into public.work_orders(appointment_id,customer_id,property_id,technician_id,complaint,organization_id,po_number,store_number,nte_amount,commercial_ticket_number)
  values(a.id,c.id,p.id,p_staff_id,trim(p_summary),c.organization_id,nullif(trim(p_po_number),''),nullif(trim(p_store_number),''),p_nte_amount,nullif(trim(p_commercial_ticket),'')) returning * into j;
  return jsonb_build_object('appointment_id',a.id,'work_order_id',j.id);
end $$;

create or replace function public.ops_reschedule_appointment(
  p_appointment_id uuid, p_start timestamptz, p_minutes integer, p_staff_id uuid
) returns void language plpgsql security invoker set search_path = '' as $$
declare a public.appointments%rowtype;
begin
  perform public.ops_require_staff();
  select * into a from public.appointments where id=p_appointment_id for update;
  if not found or a.status in ('cancelled','completed','no_show') then raise exception 'Active appointment not found'; end if;
  if p_start is null or p_start>now()+interval '2 years' then raise exception 'Choose a valid appointment time'; end if;
  if p_minutes is null or p_minutes<15 or p_minutes>480 then raise exception 'Duration must be 15 to 480 minutes'; end if;
  if p_staff_id is not null then
    perform 1 from public.crm_users where id=p_staff_id and active;
    if not found then raise exception 'Choose an active staff member'; end if;
    if exists(select 1 from public.appointments where id<>a.id and assigned_to=p_staff_id and status not in ('cancelled','no_show','completed') and scheduled_start<p_start+make_interval(mins=>p_minutes) and coalesce(scheduled_end,scheduled_start+interval '1 hour')>p_start) then raise exception 'This staff member already has an overlapping appointment'; end if;
  end if;
  update public.appointments set scheduled_start=p_start, scheduled_end=p_start+make_interval(mins=>p_minutes), assigned_to=p_staff_id where id=a.id;
  update public.work_orders set technician_id=p_staff_id where appointment_id=a.id;
end $$;

create or replace function public.ops_save_job_commercial(
  p_job_id uuid, p_po_number text, p_store_number text, p_nte_amount numeric, p_commercial_ticket text
) returns void language plpgsql security invoker set search_path = '' as $$
begin
  perform public.ops_require_staff();
  if p_nte_amount is not null and p_nte_amount < 0 then raise exception 'Not-to-exceed amount cannot be negative'; end if;
  update public.work_orders set
    po_number=nullif(trim(p_po_number),''),
    store_number=nullif(trim(p_store_number),''),
    nte_amount=p_nte_amount,
    commercial_ticket_number=nullif(trim(p_commercial_ticket),'')
  where id=p_job_id;
  if not found then raise exception 'Job not found'; end if;
  -- FOUND is set by UPDATE in PL/pgSQL.
end $$;

create or replace function public.ops_tech_progress(p_job_id uuid, p_progress text)
returns void language plpgsql security invoker set search_path = '' as $$
declare j public.work_orders%rowtype; appt_status text; job_status text;
begin
  perform public.ops_require_staff();
  select * into j from public.work_orders where id=p_job_id for update;
  if not found or j.status='cancelled' then raise exception 'Active job not found'; end if;
  if p_progress='en_route' then appt_status := 'en_route'; job_status := 'in_progress';
  elsif p_progress='on_site' then appt_status := 'on_site'; job_status := 'in_progress';
  elsif p_progress='completed' then appt_status := 'completed'; job_status := 'completed';
  else raise exception 'Choose En Route, On Site, or Completed';
  end if;
  update public.work_orders set
    status=job_status,
    started_at=case when p_progress in ('en_route','on_site') then coalesce(started_at, now()) else started_at end,
    completed_at=case when p_progress='completed' then coalesce(completed_at, now()) else completed_at end
  where id=j.id;
  if j.appointment_id is not null then
    update public.appointments set status=appt_status where id=j.appointment_id and status not in ('cancelled','no_show');
  end if;
end $$;

create or replace function public.ops_save_job_notes(p_job_id uuid, p_diagnosis text, p_work text)
returns void language plpgsql security invoker set search_path = '' as $$
begin
  perform public.ops_require_staff();
  update public.work_orders set
    diagnosis=coalesce(p_diagnosis, diagnosis),
    work_performed=coalesce(p_work, work_performed)
  where id=p_job_id;
  if not found then raise exception 'Job not found'; end if;
end $$;

create or replace function public.ops_save_job_signature(p_job_id uuid, p_path text)
returns void language plpgsql security invoker set search_path = '' as $$
begin
  perform public.ops_require_staff();
  if nullif(trim(p_path),'') is null then raise exception 'Signature path is required'; end if;
  update public.work_orders set customer_signature_path=trim(p_path) where id=p_job_id;
  if not found then raise exception 'Job not found'; end if;
  insert into public.job_files(work_order_id, uploaded_by, storage_path, file_name, file_type, category, caption)
  values (p_job_id, auth.uid(), trim(p_path), 'customer-signature.png', 'image/png', 'signature', 'Customer signature');
end $$;

-- ---------------------------------------------------------------------------
-- Dispatch
-- ---------------------------------------------------------------------------

drop function if exists public.ops_update_dispatch(uuid,text,uuid,text);
create or replace function public.ops_update_dispatch(
  p_ticket_id uuid, p_status text, p_responder_id uuid, p_notes text, p_clear_responder boolean default false
) returns void language plpgsql security invoker set search_path = '' as $$
declare t public.dispatch_tickets%rowtype;
begin
  perform public.ops_require_staff();
  select * into t from public.dispatch_tickets where id=p_ticket_id for update;
  if not found then raise exception 'Dispatch ticket not found'; end if;
  if p_status is not null and p_status not in ('new','dispatching','waiting_for_ack','accepted','dispatched','completed','cancelled','failed') then
    raise exception 'Choose a valid dispatch status';
  end if;
  if p_responder_id is not null then
    perform 1 from public.dispatch_responders where id=p_responder_id and (active or id=t.current_responder_id);
    if not found then raise exception 'Choose an active dispatch responder'; end if;
  end if;
  update public.dispatch_tickets set
    status=coalesce(p_status, status),
    current_responder_id=case when coalesce(p_clear_responder,false) then null else coalesce(p_responder_id, current_responder_id) end,
    access_notes=coalesce(p_notes, access_notes),
    accepted_at=case when coalesce(p_status, status) in ('accepted','dispatched','completed') then coalesce(accepted_at, now()) else accepted_at end,
    dispatched_at=case when coalesce(p_status, status) in ('dispatched','completed') then coalesce(dispatched_at, now()) else dispatched_at end,
    completed_at=case when coalesce(p_status, status)='completed' then coalesce(completed_at, now()) else completed_at end
  where id=t.id;
end $$;

create or replace function public.ops_save_dispatch_responder(
  p_id uuid, p_name text, p_phone text, p_priority integer, p_active boolean,
  p_after_hours boolean, p_crm_user_id uuid, p_notes text
) returns uuid language plpgsql security invoker set search_path = '' as $$
declare responder_id uuid;
begin
  perform public.ops_require_staff();
  if nullif(trim(p_name),'') is null or nullif(trim(p_phone),'') is null then raise exception 'Responder name and phone are required'; end if;
  if p_crm_user_id is not null then
    perform 1 from public.crm_users where id=p_crm_user_id;
    if not found then raise exception 'Linked staff member was not found'; end if;
  end if;
  if p_id is null then
    insert into public.dispatch_responders(name, phone, priority, active, receives_after_hours, crm_user_id, notes)
    values (trim(p_name), trim(p_phone), coalesce(p_priority,100), coalesce(p_active,true), coalesce(p_after_hours,true), p_crm_user_id, nullif(trim(p_notes),''))
    returning id into responder_id;
  else
    update public.dispatch_responders set
      name=trim(p_name), phone=trim(p_phone), priority=coalesce(p_priority, priority),
      active=coalesce(p_active, active), receives_after_hours=coalesce(p_after_hours, receives_after_hours),
      crm_user_id=p_crm_user_id, notes=nullif(trim(p_notes),''), updated_at=now()
    where id=p_id returning id into responder_id;
    if responder_id is null then raise exception 'Responder not found'; end if;
  end if;
  return responder_id;
end $$;

-- ---------------------------------------------------------------------------
-- Privileges
-- ---------------------------------------------------------------------------

revoke all on function public.ops_require_staff() from public, anon;
revoke all on function public.ops_invoice_balance_status(uuid) from public, anon;
revoke all on function public.ops_recalc_invoice(uuid) from public, anon;
revoke all on function public.ops_save_estimate(uuid,uuid,uuid,uuid,text,text,boolean,boolean,numeric,numeric,numeric,text,numeric,numeric,numeric,jsonb) from public, anon;
revoke all on function public.ops_approve_estimate(uuid,text,text,numeric,numeric,numeric) from public, anon;
revoke all on function public.ops_convert_estimate_to_invoice(uuid,date) from public, anon;
revoke all on function public.ops_save_invoice(uuid,uuid,uuid,uuid,text,numeric,date,text,jsonb) from public, anon;
revoke all on function public.ops_mark_invoice_sent(uuid) from public, anon;
revoke all on function public.ops_record_payment(uuid,numeric,text,text,text,timestamptz) from public, anon;
revoke all on function public.ops_void_invoice(uuid) from public, anon;
revoke all on function public.ops_draft_invoice(uuid,text,numeric,numeric,date) from public, anon;
revoke all on function public.ops_book_customer(uuid,uuid,timestamptz,integer,text,text,text,uuid,text,text,text,numeric,text) from public, anon;
revoke all on function public.ops_reschedule_appointment(uuid,timestamptz,integer,uuid) from public, anon;
revoke all on function public.ops_save_job_commercial(uuid,text,text,numeric,text) from public, anon;
revoke all on function public.ops_tech_progress(uuid,text) from public, anon;
revoke all on function public.ops_save_job_signature(uuid,text) from public, anon;
revoke all on function public.ops_update_dispatch(uuid,text,uuid,text,boolean) from public, anon;
revoke all on function public.ops_save_job_notes(uuid,text,text) from public, anon;
revoke all on function public.ops_save_dispatch_responder(uuid,text,text,integer,boolean,boolean,uuid,text) from public, anon;

grant execute on function public.ops_require_staff() to authenticated;
grant execute on function public.ops_invoice_balance_status(uuid) to authenticated;
grant execute on function public.ops_recalc_invoice(uuid) to authenticated;
grant execute on function public.ops_save_estimate(uuid,uuid,uuid,uuid,text,text,boolean,boolean,numeric,numeric,numeric,text,numeric,numeric,numeric,jsonb) to authenticated;
grant execute on function public.ops_approve_estimate(uuid,text,text,numeric,numeric,numeric) to authenticated;
grant execute on function public.ops_convert_estimate_to_invoice(uuid,date) to authenticated;
grant execute on function public.ops_save_invoice(uuid,uuid,uuid,uuid,text,numeric,date,text,jsonb) to authenticated;
grant execute on function public.ops_mark_invoice_sent(uuid) to authenticated;
grant execute on function public.ops_record_payment(uuid,numeric,text,text,text,timestamptz) to authenticated;
grant execute on function public.ops_void_invoice(uuid) to authenticated;
grant execute on function public.ops_draft_invoice(uuid,text,numeric,numeric,date) to authenticated;
grant execute on function public.ops_book_customer(uuid,uuid,timestamptz,integer,text,text,text,uuid,text,text,text,numeric,text) to authenticated;
grant execute on function public.ops_reschedule_appointment(uuid,timestamptz,integer,uuid) to authenticated;
grant execute on function public.ops_save_job_commercial(uuid,text,text,numeric,text) to authenticated;
grant execute on function public.ops_tech_progress(uuid,text) to authenticated;
grant execute on function public.ops_save_job_signature(uuid,text) to authenticated;
grant execute on function public.ops_update_dispatch(uuid,text,uuid,text,boolean) to authenticated;
grant execute on function public.ops_save_job_notes(uuid,text,text) to authenticated;
grant execute on function public.ops_save_dispatch_responder(uuid,text,text,integer,boolean,boolean,uuid,text) to authenticated;

commit;
