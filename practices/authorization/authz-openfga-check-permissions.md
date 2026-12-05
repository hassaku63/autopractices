---
id: authz-openfga-check-permissions
title: In OpenFGA, check permission relations like can_view, not role relations like owner
domain: authorization
kind: anti-pattern
strength: official
status: active
sources:
  - url: https://openfga.dev/docs/modeling/roles-and-permissions.md
    title: Roles and Permissions - OpenFGA
    publisher: OpenFGA project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: "if your app's checks are for the fine permissions, like `check('bob', 'booking_adder', 'trip:Europe')` instead of `check('bob', 'owner', 'trip:Europe')`, and you later decide `owners` can no longer add bookings to a `trip`, you can remove the relation within the `trip` type with no code changes in your application and all permissions will automatically honor the change."
    license: unknown
  - url: https://openfga.dev/docs/modeling/getting-started.md
    title: Get Started with Modeling - OpenFGA
    publisher: OpenFGA project
    kind: official-doc
    tier: 2
    retrieved_at: 2026-12-05
    quote: 'Avoid using the word "roles", as this ties you to an RBAC way of thinking.'
    license: unknown
verified_at: 2026-12-05
edited_at: 2026-12-05
review_interval_days: 180
---

## Claim

In an OpenFGA model, application code should ask about the action it is about to allow, through a derived permission relation such as `booking_adder` or `can_view`, and not about a role such as `owner`. Roles then stay inside the model: moving an action from one role to another, or adding a role, means editing the model only, and request handlers keep working unchanged.

## Decision questions

- Does any handler call Check with a role relation (`owner`, `editor`, `admin`) to gate an action? Is there a permission relation for that action, or should one be added?
- Is each permission relation defined only from other relations, with no direct type restriction, so that nobody can be granted the permission directly and bypass the roles?
- When you design a new feature, did you start from the objects and the actions users take on them, and find the roles along the way, instead of starting from a global list of roles?
- Is the role you have in mind tied to one object (owner of this trip, viewer of this document) rather than to the whole system? In ReBAC it usually is.
- Do model assertions cover each permission, so that moving a permission between roles is tested before it ships?

## Misuse and limits

- The rule is about checks. The application still writes tuples that assign roles to users; only the questions it asks at decision time should name permissions.
- An action whose meaning really is "is the owner", such as changing the owner, still gets its own permission relation (for example `can_change_owner`), even if today it resolves to `owner` alone.
- A model change takes effect for every check at once. Treat it like a code change: review it and run assertions, because a wrong edit silently widens or narrows access everywhere.
- Adding a permission relation per action can grow the model. Group actions that always share the same rule, but do not fall back to checking roles in code.
- The same reasoning applies to other ReBAC and policy engines, but the sources here describe OpenFGA only.
