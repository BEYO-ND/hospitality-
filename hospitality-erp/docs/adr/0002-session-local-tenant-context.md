# ADR 0002 - Session-local tenant context

**Status:** Accepted

## Context
RLS needs a tenant id that is never taken from request input.

## Decision
`app/tenant_context.py` opens a session and calls
`set_config('app.tenant_id', :tenant_id, true)` - transaction-local and bind-safe (plain `SET LOCAL` does not accept parameters). The id comes from a verified source: an access-token claim or, in local development only, a header. The context manager commits on success and rolls back on error; a mid-block commit would drop the setting, so callers never commit inside it.

## Consequences
- Missing context fails closed (the policy evaluates to false or errors).
- Background jobs set the same context from the event envelope.
- Tests can switch tenants only by opening a new context.
