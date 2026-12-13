# PP911 Insights

First-party analytics for Plumbing Paramedic 911. It is built for one plumbing company and scoped by `organization_id`, so a later white-label tenant can have its own events, leads, and invoices without sharing another company's numbers.

Nothing in this repository is applied to the production database by itself. The live site also will not store events until the ingest function is deployed.

## What v1 records

The public script is `/js/insights.js`. It is included by the production release build. It does not use cookies and it does not load a third-party library.

- Anonymous visitor id in `localStorage` (`pp911_vid`)
- Session id in `sessionStorage`, rotated after 30 minutes of inactivity
- Page views, call clicks, contact clicks, form starts, successful form submits, pricing-calculator use, and views of specials, financing, and membership pages
- UTM fields and the external referrer, without query strings
- Device class: mobile, tablet, or desktop
- City only when the request already carries a `cf-ipcity` header. The rate limit does not use the client IP.

Do Not Track and Global Privacy Control skip the script entirely. Event properties allow only `form_id`, `surface`, `experiment`, `variant`, `page_kind`, and `link_kind`. Names, phones, emails, and street addresses are dropped in the browser and again in the ingest function.

A successful website form sends the anonymous visitor id to `website-lead-capture`. After the SQL below is applied, a new lead copies that id from the matching intake row. Insights can then connect a campaign to the lead, the booking, and invoice revenue. The visitor id is not a name or a phone number.

## Turn it on

Do these in order. Stop if a step fails. Do not deploy the website lead function before the SQL, or leave it deployed if the SQL is rolled back. The updated lead function retries without the new columns if they are missing, so an early deploy does not drop leads, but visitor linking waits for the columns.

1. Open the Supabase SQL editor for project `wuwgvtjktppjueiykcww` and run `docs/insights.sql`. That creates `analytics_events`, `analytics_ingest_rate_limits`, the staff-only `insights_bundle` report, and the lead visitor-id columns and triggers.
2. Deploy the ingest function with JWT verification off. The browser must not hold a service-role key. From a machine logged into the Supabase CLI:

   ```bash
   supabase functions deploy insights-ingest --no-verify-jwt --project-ref wuwgvtjktppjueiykcww
   ```

   The source is `supabase/functions/insights-ingest/`. Confirm with a browser or curl:

   ```bash
   curl -s https://wuwgvtjktppjueiykcww.supabase.co/functions/v1/insights-ingest
   ```

   The response should be `{"ok":true,"service":"insights-ingest","version":2}`.
3. Deploy the updated website lead function so form submits can store the visitor id:

   ```bash
   supabase functions deploy website-lead-capture --no-verify-jwt --project-ref wuwgvtjktppjueiykcww
   ```

   Source: `supabase/functions/website-lead-capture/`. A GET to that function should report `"version":6`.
4. Merge the site change. The release build injects `/js/insights.js` on public pages. `/ops/` does not load the public tracker.
5. Sign in to `/ops/` and open **Insights**. Choose 7, 30, or 90 days. **Preview sample data** draws fictional numbers in the browser and does not write to the database.

Until step 2 is done, the public script fails silently and the marketing site keeps working. Until step 1 is done, the Insights tab explains that the SQL has not been applied.

Rate limiting does not use `CF-Connecting-IP` or `X-Forwarded-For`. A caller can set those headers on a request to Supabase. `insights_take_budget` instead allows 1,500 events an hour for the organization and 60 an hour for one visitor id, in one database transaction. Rows older than a week can be deleted later. They are not required for the report.

When a second organization exists, set `crm_users.organization_id` or add one active `organization_members` row for each staff login. Until a login is assigned, Insights refuses to pick an organization rather than mixing two companies. Today there is one active organization, so the current owner login works without that assignment.

## Experiments

No experiment changes the live site in this version. The helper assigns a variant from a hash of the visitor id and the experiment name, so the same visitor always sees the same variant:

```html
<script>
  document.addEventListener('DOMContentLoaded', function () {
    var variant = window.PP911Insights.variant('dispatch-promise', ['control', 'plain']);
    if (variant === 'plain') {
      /* swap a headline here */
    }
  });
</script>
```

The script records `experiment_exposure` once per session and `experiment_conversion` when that visitor calls or submits a form. The Insights tab shows exposed visitors, converted visitors, and the rate. Keep variant names short slugs. Do not put customer details in them.

## Session replay (not in v1)

Add this later as its own table and storage bucket. Do not stuff replay payloads into `analytics_events`.

- Vendor [rrweb](https://github.com/rrweb-io/rrweb) the same way `ops/vendor/` vendors Supabase: pin a version, check the file hash, serve it from this site. The production CSP blocks third-party script hosts.
- Mask every input (`maskAllInputs`) and block form fields, so typed names, phones, and addresses never enter the recording.
- Record only sessions that click a phone link or submit a form, and keep the recording for 14 days.
- Store the compressed events in a private Supabase Storage bucket. `analytics_replays` holds `organization_id`, `session_id`, `storage_path`, and `created_at`, with the same staff-only read policy as `analytics_events`.
- The Insights tab would request a short-lived signed URL. Anonymous visitors never get a read URL.

## Weekly AI summary (not in v1)

Add a scheduled edge function, `insights-summary`, that calls `insights_bundle` for 7 days with the service role and sends only that aggregate JSON to a model. The prompt gets counts, sources, and revenue totals. It does not get lead names, phones, emails, addresses, or raw form text.

Store the paragraph in `analytics_summaries` (`organization_id`, `week_start`, `summary`, `created_at`) and show the latest row on the Insights tab. Keep the model API key in a Supabase secret. The browser never calls the model directly.
