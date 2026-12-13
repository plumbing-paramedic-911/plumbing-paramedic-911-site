-- PP911 Insights. NOT APPLIED.
-- Adding this file to the repository does not change the production database.
-- Apply it in the Supabase SQL editor before deploying supabase/functions/insights-ingest.
-- Setup steps: docs/insights.md
--
-- organization_id is the tenant key already used by leads, customers, and invoices.
-- The public tracker sends an organization slug. The ingest function resolves it server-side.

begin;

create table if not exists public.analytics_events (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid not null references public.organizations(id),
  event_id uuid not null,
  event_name text not null,
  properties jsonb not null default '{}'::jsonb,
  visitor_id text not null,
  session_id text not null,
  page text,
  referrer text,
  utm_source text,
  utm_medium text,
  utm_campaign text,
  utm_term text,
  utm_content text,
  device text,
  city text,
  lead_id uuid references public.leads(id) on delete set null,
  created_at timestamptz not null default now(),
  constraint analytics_events_name_chk check (event_name in (
    'page_view','call_click','contact_click','form_start','form_submit',
    'calculator_use','special_view','financing_view','membership_view',
    'shop_view','product_click',
    'experiment_exposure','experiment_conversion'
  )),
  constraint analytics_events_device_chk check (device is null or device in ('mobile','tablet','desktop')),
  constraint analytics_events_properties_chk check (jsonb_typeof(properties) = 'object')
);

do $$ begin
  if not exists (select 1 from pg_constraint where conname = 'analytics_events_org_event_id') then
    alter table public.analytics_events
      add constraint analytics_events_org_event_id unique (organization_id, event_id);
  end if;
end $$;

create index if not exists analytics_events_org_created_idx
  on public.analytics_events (organization_id, created_at desc);
create index if not exists analytics_events_org_visitor_idx
  on public.analytics_events (organization_id, visitor_id);

create table if not exists public.analytics_ingest_rate_limits (
  id bigint generated always as identity primary key,
  bucket_key text not null,
  events integer not null,
  created_at timestamptz not null default now(),
  constraint analytics_ingest_rate_limits_events_chk check (events between 1 and 20)
);
create index if not exists analytics_ingest_rate_limits_bucket_created_idx
  on public.analytics_ingest_rate_limits (bucket_key, created_at desc);

alter table public.receptionist_intake
  add column if not exists analytics_visitor_id text,
  add column if not exists analytics_session_id text;
alter table public.leads
  add column if not exists analytics_visitor_id text,
  add column if not exists analytics_session_id text;

comment on table public.analytics_events is
  'First-party PP911 Insights events. No names, phones, emails, or street addresses.';
comment on table public.analytics_ingest_rate_limits is
  'Ingest budgets for insights-ingest. Keys are org and visitor-id hashes, never a client-supplied IP header.';

alter table public.analytics_events enable row level security;
alter table public.analytics_ingest_rate_limits enable row level security;
revoke all on public.analytics_events from anon, authenticated;
revoke all on public.analytics_ingest_rate_limits from anon, authenticated;
grant select on public.analytics_events to authenticated;
grant select, insert on public.analytics_events to service_role;

-- Staff see one organization: their crm_users.organization_id, else their single
-- organization_members row, else the only active organization. A later second
-- company stays hidden until that login is assigned.
create or replace function private.insights_org_id()
returns uuid
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  org uuid;
  memberships integer;
  companies integer;
begin
  if not private.is_crm_staff() then
    return null;
  end if;
  select c.organization_id into org
  from public.crm_users c
  where c.id = (select auth.uid());
  if org is not null then
    return org;
  end if;
  select count(distinct m.organization_id) into memberships
  from public.organization_members m
  where m.user_id = (select auth.uid()) and m.active;
  if memberships = 1 then
    select m.organization_id into org
    from public.organization_members m
    where m.user_id = (select auth.uid()) and m.active
    limit 1;
    return org;
  end if;
  if memberships > 1 then
    return null;
  end if;
  select count(*) into companies from public.organizations o where o.active;
  if companies = 1 then
    select o.id into org from public.organizations o where o.active limit 1;
    return org;
  end if;
  return null;
end $$;

revoke all on function private.insights_org_id() from public, anon;
grant execute on function private.insights_org_id() to authenticated;

drop policy if exists analytics_events_staff_read on public.analytics_events;
create policy analytics_events_staff_read on public.analytics_events
  for select to authenticated
  using (organization_id = private.insights_org_id());

-- Copy the anonymous visitor id from the website intake onto the new lead.
-- Matching is the phone already stored on both rows. The id itself is not PII.
create or replace function private.insights_attach_visitor()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
declare
  phone_key text;
  visitor text;
  session text;
begin
  if new.analytics_visitor_id is not null then
    return new;
  end if;
  phone_key = right(regexp_replace(coalesce(new.phone, ''), '[^0-9]', '', 'g'), 10);
  if length(phone_key) < 10 then
    return new;
  end if;
  select i.analytics_visitor_id, i.analytics_session_id
    into visitor, session
  from public.receptionist_intake i
  where i.analytics_visitor_id is not null
    and i.created_at > now() - interval '30 minutes'
    and right(regexp_replace(coalesce(i.phone, ''), '[^0-9]', '', 'g'), 10) = phone_key
    and (i.organization_id is not distinct from new.organization_id
      or i.organization_id is null
      or new.organization_id is null)
  order by i.created_at desc
  limit 1;
  if visitor is not null then
    new.analytics_visitor_id = visitor;
    new.analytics_session_id = session;
  end if;
  return new;
end $$;

create or replace function private.insights_link_events()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if new.analytics_visitor_id is null then
    return new;
  end if;
  update public.analytics_events
  set lead_id = new.id
  where lead_id is null
    and visitor_id = new.analytics_visitor_id
    and organization_id is not distinct from new.organization_id
    and created_at > now() - interval '30 days';
  return new;
end $$;

revoke all on function private.insights_attach_visitor() from public, anon;
revoke all on function private.insights_link_events() from public, anon;
grant execute on function private.insights_attach_visitor() to authenticated, service_role;
grant execute on function private.insights_link_events() to authenticated, service_role;

drop trigger if exists leads_attach_analytics_visitor on public.leads;
create trigger leads_attach_analytics_visitor
  before insert on public.leads
  for each row execute function private.insights_attach_visitor();

drop trigger if exists leads_link_analytics_events on public.leads;
create trigger leads_link_analytics_events
  after insert on public.leads
  for each row execute function private.insights_link_events();

create or replace function public.insights_bundle(p_days integer)
returns jsonb
language plpgsql
stable
security invoker
set search_path = ''
as $$
declare
  org uuid;
  days integer;
  since timestamptz;
  year_start timestamptz;
  single_org boolean;
  event_cap integer := 8000;
  row_cap integer := 2000;
begin
  if not private.is_crm_staff() then
    raise exception 'Staff access required';
  end if;
  org := private.insights_org_id();
  if org is null then
    raise exception 'This login is not assigned to one organization';
  end if;
  days := least(greatest(coalesce(p_days, 30), 1), 366);
  since := now() - make_interval(days => days);
  year_start := now() - interval '365 days';
  single_org := (select count(*) = 1 from public.organizations where active);
  return jsonb_build_object(
    'organization_id', org,
    'from', since,
    'to', now(),
    'truncated',
      (select count(*) from public.analytics_events e
        where e.organization_id = org and e.created_at >= since) > event_cap,
    -- Annual repeat-customer totals and the selected window's invoiced revenue are
    -- counted here, before the invoice row cap, so a long history cannot turn a
    -- repeat customer into a first-time customer.
    'retention', coalesce((
      select jsonb_build_object(
        'invoicedCustomers', count(*),
        'repeatCustomers', count(*) filter (where n >= 2),
        'repeatRevenue', coalesce(sum(revenue) filter (where n >= 2), 0),
        'firstRevenue', coalesce(sum(revenue) filter (where n < 2), 0)
      )
      from (
        select i.customer_id, count(*) as n, coalesce(sum(i.total), 0) as revenue
        from public.invoices i
        where i.created_at >= year_start
          and i.status not in ('void', 'draft')
          and (i.organization_id = org or (single_org and i.organization_id is null))
        group by i.customer_id
      ) kept
    ), jsonb_build_object('invoicedCustomers', 0, 'repeatCustomers', 0, 'repeatRevenue', 0, 'firstRevenue', 0)),
    'window_revenue', coalesce((
      select jsonb_build_object(
        'total', coalesce(sum(i.total) filter (where i.status not in ('void', 'draft')), 0),
        'count', count(*) filter (where i.status not in ('void', 'draft'))
      )
      from public.invoices i
      where i.created_at >= since
        and (i.organization_id = org or (single_org and i.organization_id is null))
    ), jsonb_build_object('total', 0, 'count', 0)),
    'invoices_truncated', (
      select count(*) > row_cap
      from public.invoices i
      where i.created_at >= year_start
        and (i.organization_id = org or (single_org and i.organization_id is null))
    ),
    'events', coalesce((
      select jsonb_agg(jsonb_build_object(
        'event_name', s.event_name,
        'properties', s.properties,
        'visitor_id', s.visitor_id,
        'session_id', s.session_id,
        'page', s.page,
        'referrer', s.referrer,
        'utm_source', s.utm_source,
        'utm_medium', s.utm_medium,
        'utm_campaign', s.utm_campaign,
        'device', s.device,
        'city', s.city,
        'lead_id', s.lead_id,
        'created_at', s.created_at
      ) order by s.created_at)
      from (
        select * from public.analytics_events e
        where e.organization_id = org and e.created_at >= since
        order by e.created_at desc
        limit event_cap
      ) s
    ), '[]'::jsonb),
    'leads', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', s.id, 'source', s.source, 'status', s.status, 'created_at', s.created_at,
        'analytics_visitor_id', s.analytics_visitor_id, 'customer_id', s.customer_id,
        'is_test', s.caller_name ilike 'SYSTEM TEST%'
      ))
      from (
        select * from public.leads l
        where l.created_at >= since
          and (l.organization_id = org or (single_org and l.organization_id is null))
        order by l.created_at desc
        limit row_cap
      ) s
    ), '[]'::jsonb),
    'appointments', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', s.id, 'lead_id', s.lead_id, 'customer_id', s.customer_id,
        'status', s.status, 'created_at', s.created_at
      ))
      from (
        select * from public.appointments a
        where a.created_at >= since
          and (a.organization_id = org or (single_org and a.organization_id is null))
        order by a.created_at desc
        limit row_cap
      ) s
    ), '[]'::jsonb),
    'work_orders', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', s.id, 'customer_id', s.customer_id, 'status', s.status, 'created_at', s.created_at
      ))
      from (
        select * from public.work_orders w
        where w.created_at >= since
          and (w.organization_id = org or (single_org and w.organization_id is null))
        order by w.created_at desc
        limit row_cap
      ) s
    ), '[]'::jsonb),
    'invoices', coalesce((
      select jsonb_agg(jsonb_build_object(
        'id', s.id, 'customer_id', s.customer_id, 'status', s.status,
        'total', s.total, 'created_at', s.created_at
      ))
      from (
        select * from public.invoices i
        where i.created_at >= year_start
          and (i.organization_id = org or (single_org and i.organization_id is null))
        order by i.created_at desc
        limit row_cap
      ) s
    ), '[]'::jsonb)
  );
end $$;

revoke all on function public.insights_bundle(integer) from public, anon;
grant execute on function public.insights_bundle(integer) to authenticated;

-- One transaction decides whether this batch may be stored. The cap does not
-- read CF-Connecting-IP or X-Forwarded-For, because a direct caller can set both.
-- 1,500 events an hour for the organization, and 60 an hour for one visitor.
create or replace function public.insights_take_budget(p_org uuid, p_events integer, p_visitors jsonb)
returns boolean
language plpgsql
volatile
security definer
set search_path = ''
as $$
declare
  org_key text;
  used integer;
  item record;
  visitor_hash text;
  visitor_events integer;
  visitor_used integer;
  charged integer := 0;
begin
  if p_org is null or p_events is null or p_events < 1 or p_events > 20 then
    return false;
  end if;
  if jsonb_typeof(p_visitors) is distinct from 'array'
     or jsonb_array_length(p_visitors) < 1
     or jsonb_array_length(p_visitors) > 20 then
    return false;
  end if;
  perform pg_catalog.pg_advisory_xact_lock(pg_catalog.hashtextextended('pp911-insights:' || p_org::text, 0));
  org_key := 'org:' || p_org::text;
  select coalesce(sum(events), 0) into used
  from public.analytics_ingest_rate_limits
  where bucket_key = org_key and created_at > pg_catalog.now() - interval '1 hour';
  if used + p_events > 1500 then
    return false;
  end if;
  for item in select jsonb_array_elements(p_visitors) as value loop
    visitor_hash := item.value->>'hash';
    visitor_events := (item.value->>'events')::integer;
    if visitor_hash is null or visitor_hash !~ '^[0-9a-f]{64}$'
       or visitor_events is null or visitor_events < 1 or visitor_events > 20 then
      return false;
    end if;
    charged := charged + visitor_events;
    select coalesce(sum(events), 0) into visitor_used
    from public.analytics_ingest_rate_limits
    where bucket_key = org_key || ':visitor:' || visitor_hash
      and created_at > pg_catalog.now() - interval '1 hour';
    if visitor_used + visitor_events > 60 then
      return false;
    end if;
  end loop;
  if charged <> p_events then
    return false;
  end if;
  insert into public.analytics_ingest_rate_limits(bucket_key, events) values (org_key, p_events);
  for item in select jsonb_array_elements(p_visitors) as value loop
    insert into public.analytics_ingest_rate_limits(bucket_key, events)
    values (org_key || ':visitor:' || (item.value->>'hash'), (item.value->>'events')::integer);
  end loop;
  return true;
end $$;

revoke all on function public.insights_take_budget(uuid, integer, jsonb) from public, anon, authenticated;
grant execute on function public.insights_take_budget(uuid, integer, jsonb) to service_role;

-- Databases created before the equipment shop keep the old event check until this runs.
alter table public.analytics_events drop constraint if exists analytics_events_name_chk;
alter table public.analytics_events
  add constraint analytics_events_name_chk check (event_name in (
    'page_view','call_click','contact_click','form_start','form_submit',
    'calculator_use','special_view','financing_view','membership_view',
    'shop_view','product_click',
    'experiment_exposure','experiment_conversion'
  ));

commit;
