---
id: tenant-rls-owner-bypass
title: Do not serve tenant traffic as a role that owns the tables or bypasses row security
domain: multitenancy
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
    title: "5.10. Row Security Policies"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "Superusers and roles with the BYPASSRLS attribute always bypass the row security system when accessing a table. Table owners normally bypass row security as well, though a table owner can choose to be subject to row security with ALTER TABLE ... FORCE ROW LEVEL SECURITY"
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

PostgreSQL row security policies never apply to superusers or roles with `BYPASSRLS`, and normally not to the table's owner. An application connected as one of these roles can read and change every tenant's rows. Connect the application as a role that is not a superuser, lacks `BYPASSRLS`, and does not own the tables, or make the owner subject to the policies with `FORCE ROW LEVEL SECURITY`.

## Decision questions

- Which role does the application connect as? If it is a superuser, has `BYPASSRLS`, or owns the protected tables without `FORCE ROW LEVEL SECURITY`, the policies do not filter its queries.
- Must the owning role itself be filtered? `ALTER TABLE ... FORCE ROW LEVEL SECURITY` makes the owner subject to the policies; superusers and `BYPASSRLS` roles still bypass them.
- Which role owns the tables? Only the owner can enable or disable row security and add policies to a table, so keep that role separate from the one that serves tenant requests.
- Were the policies tested as the role the application actually uses? A test run as a superuser, or as the owner without `FORCE ROW LEVEL SECURITY`, sees all rows whatever the policies say.

## Misuse and limits

- `FORCE ROW LEVEL SECURITY` does not help against superusers or `BYPASSRLS` roles; they always bypass row security.
- Enabling row security with no policy denies all rows by default, but only to roles that are subject to row security; the owner is typically not.
- Row security filters rows, so it places no limit on `TRUNCATE` or `REFERENCES`, which act on a table as a whole. Check whether the application role holds either privilege: a tenant policy will not restrain it.
- To keep data consistent, PostgreSQL evaluates unique, primary key, and foreign key constraints against every row, including rows the policies hide. The documentation warns that schemas and policies must be designed so that these checks do not leak information about hidden rows as a covert channel.
- Turning row security off with `ALTER TABLE` leaves the policies defined but stops enforcing them. From then on only `GRANT` privileges decide access, and a role with those privileges can read and change every tenant's rows.
