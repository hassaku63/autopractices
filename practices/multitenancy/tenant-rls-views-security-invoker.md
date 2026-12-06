---
id: tenant-rls-views-security-invoker
title: Set security_invoker on PostgreSQL views over row-level-security tables so the caller's tenant policies apply
domain: multitenancy
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-createview.html
    title: "PostgreSQL Documentation: CREATE VIEW"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "If any of the underlying base relations has row-level security enabled, then by default, the row-level security policies of the view owner are applied, and access to any additional relations referred to by those policies is determined by the permissions of the view owner."
    license: unknown
  - url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
    title: "PostgreSQL Documentation: Row Security Policies"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Superusers and roles with the BYPASSRLS attribute always bypass the row security system when accessing a table. Table owners normally bypass row security as well, though a table owner can choose to be subject to row security with ALTER TABLE ... FORCE ROW LEVEL SECURITY."
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 90
---

## Claim

By default, a PostgreSQL view reads its base tables with the view owner's permissions, and on tables with row-level security the owner's policies apply, not the caller's.
Superusers, BYPASSRLS roles, and normally table owners skip row security, so a view one of them owns can show every tenant's rows to anyone allowed to query the view.
Set `security_invoker = true` on views over tenant tables so the caller's policies and permissions apply.

## Decision questions

- Which role owns each view that reads a table with row-level security? If it is a superuser, a role with BYPASSRLS, or the table owner without FORCE ROW LEVEL SECURITY, every user of the view gets that bypass.
- Do the views that tenants or the application role query have `security_invoker` set? The option can be added to an existing view with ALTER VIEW, without recreating it.
- With `security_invoker`, the caller needs permissions on the view and on its underlying base relations. Have those grants been made to the tenant-facing role?
- Are rows written through an updatable view? By default the view owner needs the privileges on the base relations and the writer does not; with `security_invoker`, the writer needs them.
- Are views nested? A security invoker view always checks its base relations with the current user's permissions, even when reached through a view that lacks the option, so confirm that `security_invoker` is set on each view that reads a protected table directly.

## Misuse and limits

- `security_barrier` is a different option. The documentation describes it as making the view's own conditions run before conditions the user adds; switching base-table access to the caller is what `security_invoker` does.
- `security_invoker` does not change how functions in the view run. A SECURITY DEFINER function called by the view still runs with its owner's privileges, and the row security page notes that such functions can reach data the caller cannot.
- FORCE ROW LEVEL SECURITY makes a table owner subject to policies, but superusers and BYPASSRLS roles always bypass row security, so it does not fix a view owned by one of them.
- Running a view with the owner's permissions is a documented way to give restricted access to underlying tables, so a view without `security_invoker` may be intentional. The documentation also warns that not every view is secure against tampering.
- Views are not the only path around policies: referential integrity checks always bypass row security, and the documentation warns they can leak information through covert channels.
