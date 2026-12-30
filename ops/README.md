# PP911 Operations

Private, installable owner dashboard for Plumbing Paramedic 911.

## Current modules
- Dashboard
- Leads
- Customers
- Schedule
- Work orders
- Emergency dispatch
- Darla/Vapi call history
- Flat-rate price book
- Estimates and field calculators
- Invoices
- Technician field jobs
- Staff management
- Insights (first-party website analytics, funnel, repeat customers, experiments)

## Backend
Supabase project `wuwgvtjktppjueiykcww` is the system of record. Public website forms, AI receptionist workflows, dispatch, and the operations app are intended to converge on the canonical field-service tables: `customers`, `properties`, `leads`, `appointments`, `work_orders`, `estimates`, `invoices`, plus dispatch/call tables.

## Security
The app uses Supabase Auth and RLS. The publishable browser key is intentionally public; privileged database credentials are never shipped to the browser. Owner activation is complete; the one-time owner claim RPC is no longer exposed to ordinary authenticated users. New staff logins remain inactive until approved by an owner/admin.

## Install
Open `/ops/` in a supported mobile browser and use **Add to Home screen** / **Install app**. The PWA shell is cached, while live CRM data still requires a network connection.

## Browser dependency and validation

Supabase JS 2.117.3 is served from `ops/vendor/`, because the production CSP permits same-origin scripts and blocks third-party CDNs. `vendor/supabase-lock.json` records the official npm tarball, its verified SHA-512 integrity, and the browser file SHA-256. The upstream MIT license is included. Updates must pin a version, verify npm integrity, update the HTML/service-worker paths, and rerun validation.

Run `node --test tools/test_ops.cjs` plus the repository release checks. Browser verification should use the production CSP and confirm that empty signup shows validation feedback without creating an account. Owner signup and setup-code entry must be completed by the owner; do not put their credentials in logs or test fixtures.

## Operations workflow release

Apply `docs/ops-workflow.sql` to the production database **before** merging/deploying the workflow UI. The SQL has not been applied merely by adding it to this repository. It adds lead acknowledgment fields and six `SECURITY INVOKER` RPCs. They explicitly require CRM staff and retain existing RLS. Anonymous callers cannot execute them. Invoice INSERT and identity-sequence USAGE are granted to authenticated callers subject to the existing staff-only invoice policy. No DELETE permission is added.

The Dashboard shows urgent and emergency leads awaiting acknowledgment. On-screen reminders become overdue at 15 minutes for emergencies and 60 minutes for urgent requests. These are review thresholds, not promised service arrival times. The tab refreshes once per minute while visible and no form is open. This release does not send SMS/email alerts, notify technicians, or auto-dispatch historical leads.

Booking an active lead atomically links/reuses its customer and property, creates an appointment and job, and marks the lead booked. Repeated submissions return the existing booking. Assigned staff overlap is checked during booking. Eastern-time conversion rejects ambiguous or nonexistent daylight-saving times. Booking safely replaces an `Unknown Caller` customer name when the linked lead supplies a known name. Existing named customers are preserved.

Jobs support technician, status, diagnosis and work notes. Technician changes also update the linked appointment and check for scheduling conflicts. Appointment statuses remain separately editable. Draft invoices are created from jobs with validated subtotal and tax; repeats return the existing non-void invoice.

## Field-service money loop and technician workflow

Apply `docs/ops-field-service.sql` to the production database **before** merging/deploying this UI. Adding the file to the repository does not change Supabase. The migration is idempotent. It adds estimate/customer links, Good/Better/Best option fields, invoice line and payment grants, QuickBooks/Square ID columns, commercial/NTS work-order fields, dispatch update grants, a private `job-files` storage bucket, and staff-only RPCs. Anonymous callers cannot execute the new RPCs or read CRM tables.

Saved estimates write `estimates` and `estimate_items`, linked to a customer, property, and optional work order. Existing `standard` price-book rows stay valid; Good / Better / Best lines can be mixed on one estimate. Approval records the chosen tier, timestamp, and optional signature path. One click converts an approved estimate into an itemized invoice.

Invoices store lines in `invoice_items`. Payments record in `billing_payments` and update balance plus status (`draft`, `sent`, `partial`, `paid`, `void`). Staff can edit, print, mark sent, record cash/check/card/Square/QuickBooks payments, and void unpaid invoices.

Schedule keeps the list view and adds Day/Week boards filterable by technician, plus rescheduling. Existing customers can be booked without creating a lead first. Customer detail shows properties, leads, jobs, estimates, and invoices.

The Field tab is the truck view: assigned/today’s jobs, En Route / On Site / Completed, notes, linked estimate and invoice, photo upload to `job-files`, and HTML5 signature capture saved to `work_orders.customer_signature_path`.

Dispatch tickets can be acknowledged, assigned, and updated. Owners and admins manage staff through `set_staff_access`. A technician such as Blake Callaway creates a login on `/ops/`, then an owner activates the account.

Search is available on Leads, Customers, and Price Book. Active lists exclude test records and spam-only customers without deleting them; All records restores visibility. The customer editor flags possible phone duplicates. Data is paged rather than silently truncated at 50/100 records; a section reports an error above the 20,000-record safety limit. A failed query leaves other sections usable and provides a retry button.

## Estimates and field calculators

The Estimates tab builds a customer-ready estimate, prints it, and can save it to `estimates` / `estimate_items` after `docs/ops-field-service.sql` is applied.

Lines come from three places: the production price book (searched from `price_book_items`, loaded the first time the tab is opened; Refresh prices reloads the catalog without repricing existing estimate lines), the field calculators, or a custom line.

Pricing basis is automatic. Book lines price from the book's own `standard_price`, `member_price`, `standard_ot_price` and `member_ot_price` columns. Custom and calculator lines fall back to the published VIP Diamond Plan rate of 15% and the book's 1.40x after-hours factor. The service/diagnostic call is a flat $79 / $99 / $158 fee by time of day and is never discounted or upcharged, because the time is already priced into the fee. The printed arithmetic reconciles on paper: standard subtotal plus the after-hours adjustment minus plan savings equals what is charged. A manual discount is capped at the work and spread across the taxable share, so tax is never charged on money the customer does not pay.

Calculators cover pipe runs (material and labor by material, size, length and working conditions), trenching (depth, surface cut and restoration), whole-home repipes (fixtures, stories, material) and water heater sizing (peak-hour demand). Their figures are starting points for the estimate, not published prices.

Printing uses the browser's own print dialog rather than a PDF library: no dependency, works offline, and on a phone it is Share -> Print -> Save to Files with selectable text. The sheet is `display:none` on screen and is the only visible element in print media.

Estimate validation: `node --test tools/test_estimator.cjs` covers the pricing basis, the reconciliation, the discount cap, each calculator, and HTML escaping of customer-supplied text.

## Insights

The Insights tab reads `insights_bundle` after `docs/insights.sql` is applied. The public tracker is `/js/insights.js`. Turning it on is a manual Supabase step; adding the SQL file does not change production. Follow `docs/insights.md`. Preview sample data stays in the browser.

Validation: `node --test tools/test_ops.cjs tools/test_ops_workflows.cjs tools/test_estimator.cjs tools/test_ops_field_service.cjs tools/test_insights.cjs`, production release build, internal links, redirects, desktop/mobile browser preview with fictional records, booking/job/invoice flow, and a simulated failed invoice query. Before live deployment also run a rollback-only database integration test under an authenticated staff role and a denied nonstaff role.
