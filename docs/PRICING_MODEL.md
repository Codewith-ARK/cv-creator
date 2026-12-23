# Pricing and entitlements — v0.6.1

## Implemented now

The plan catalog is defined in `backend/app/modules/billing/plans.py` and served by `router.py`. It has a schema version, typed plan IDs, typed feature keys, amounts in integer minor currency units and billing intervals. Free is available at USD 0. Pro is a planned placeholder: it has no prices, no checkout and no assignable subscription. All users are Free; restrictions are disabled. `permitted_if_implemented` does not assert that a feature is shipped. No account-level subscription record is needed at this stage.

| API | Access | Result |
|---|---|---|
| GET /api/v1/billing/plans | Public | Catalog; no checkout; no locks |
| GET /api/v1/billing/me | Verified identity | Free effective plan; billing not configured |

No mutation endpoint accepts a plan ID. Future frontend visibility is not authorization. Once paid access is implemented, server-side permissions must enforce it consistently on relevant endpoints. Tests include invalid credentials and attempts to select Pro.

```mermaid
flowchart LR
    A[Plan catalog] --> B[Entitlement resolver]
    C[Verified identity] --> B
    B --> D[Free access]
    B -. Future approved subscriptions .-> E[Paid entitlements]
    E -. Future .-> F[Server authorization]
```

## Later, only after approval

Possible `subscriptions` table: user FK, provider reference, provider customer ID, plan ID, status, current period end, cancellation flag, timestamps. A separate processed webhook event record may be needed for idempotency. Exact provider, pricing, taxes, cancellation and downgrade semantics, retention policy, indexes and migrations must be decided then. Do not create these tables now. The backend currently has no checkout, webhooks, recurring billing, paid grants or persistent subscription state. Free mode does not impose any proposed quotas yet.

The initial product should not prevent users from accessing or exporting their own career data after downgrade. No paid feature or amount is approved beyond the free tier. No new external service or charge was introduced.
