---
id: tenant-rls-restrictive-policy
title: Put the tenant filter in a RESTRICTIVE row-level security policy, since permissive policies are ORed together
domain: multitenancy
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://www.postgresql.org/docs/current/sql-createpolicy.html
    title: CREATE POLICY
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "All permissive policies which are applicable to a given query will be combined together using the Boolean “ OR ” operator."
    license: unknown
  - url: https://www.postgresql.org/docs/current/ddl-rowsecurity.html
    title: "5.10. Row Security Policies"
    publisher: The PostgreSQL Global Development Group
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-06
    quote: "When multiple policies apply to a given query, they are combined using either OR (for permissive policies, which are the default) or using AND (for restrictive policies)."
    license: unknown
verified_at: 2026-12-06
edited_at: 2026-12-06
review_interval_days: 180
---

## Claim

A PostgreSQL policy created without `AS RESTRICTIVE` is permissive, and a row is visible if any one applicable permissive policy lets it through. So a tenant check written as a plain policy can be bypassed by any other permissive policy covering the same command and role whose expression admits rows of other tenants. Make the tenant check `AS RESTRICTIVE`, so every row must satisfy it, and let a separate permissive policy grant the base access.

## Decision questions

- Is the tenant predicate in a policy created without `AS RESTRICTIVE`? Then any other permissive policy for the same command and role with a looser expression lets rows of other tenants through.
- Does the table carry, or might it gain, extra policies for admins, support staff, or shared rows? Keep the tenant check restrictive so those policies can only grant access within it.
- Does the table have restrictive policies and nothing else? Then policies give access to no row at all; a permissive policy has to grant the base access.

## Misuse and limits

- Restrictive policies are ANDed with one another and with the result of the permissive ones, so a restrictive policy cannot be used to grant access.
- When an `UPDATE` or `ALL` policy has only a `USING` expression, PostgreSQL applies that expression to the new row as well; an `INSERT` policy accepts only `WITH CHECK`. Check which expression guards rows being written.
