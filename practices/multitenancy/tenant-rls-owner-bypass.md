---
id: tenant-rls-owner-bypass
title: Do not serve tenant traffic as a role that owns the tables or bypasses row security
domain: multitenancy
kind: anti-pattern
strength: official
status: draft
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
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

PostgreSQL row security policies never apply to superusers or roles with `BYPASSRLS`, and normally not to the table's owner. An application connected as one of these roles reads and changes every tenant's rows. Connect the application as a role that is not a superuser, lacks `BYPASSRLS`, and does not own the tables, or make the owner subject to the policies with `FORCE ROW LEVEL SECURITY`.

## Decision questions

- Which role does the application connect as? If it is a superuser, has `BYPASSRLS`, or owns the protected tables, the policies do not filter its queries.
- Must the owning role itself be filtered? `ALTER TABLE ... FORCE ROW LEVEL SECURITY` makes the owner subject to the policies; superusers and `BYPASSRLS` roles still bypass them.
- Which role owns the tables? Only the owner can enable or disable row security and add policies to a table, so keep that role separate from the one that serves tenant requests.
- Were the policies tested as the role the application actually uses? A test run as the owner or a superuser sees all rows whatever the policies say.

## Misuse and limits

- `FORCE ROW LEVEL SECURITY` does not help against superusers or `BYPASSRLS` roles; they always bypass row security.
- Enabling row security with no policy denies all rows by default, but only to roles that are subject to row security; the owner is typically not.
- Operations that apply to the whole table, such as `TRUNCATE` and `REFERENCES`, are not subject to row security, so grant those privileges to the application role with care.
- Referential integrity checks (unique and primary key constraints, foreign key references) always bypass row security; design schemas and policies so these checks do not leak information through covert channels.
- Disabling row security on a table keeps its policies but ignores them, and all rows become visible and modifiable under the ordinary SQL privileges.
