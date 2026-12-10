# A checkout operator can sign out the other sessions

This example follows one storefront handoff: a seller is preparing an asset, a buyer has posted an update, and the checkout operator needs a compact view of the account's active sessions before handing the order to fulfillment. Infrai keeps that session work behind one key and one API; the surrounding service stays ordinary Python.

## The working path

Run the script with `INFRAI_API_KEY` set and a user id supplied on the command line:

```bash
export INFRAI_API_KEY=your-key
python3 run_storefront.py user_42 --keep-session session_current
```

The script calls `GET /v1/auth/session/list_for_user/{user_id}`, prints the sessions, and then revokes every session except the one named by `--keep-session`. A write sends the session id both in the URL and body, so a retried revoke has the same business target.

The local decision is deliberately visible in `src/session_service.py`: `select_other_sessions` receives the current session and returns only sessions belonging to other devices. Its input is a `SessionInventory` with the seller asset, buyer update, and order handoff attached, which gives the checkout workflow a place to carry its context without sending those fields to the auth endpoint.

## Why this shape

The alternatives were an in-house session table, a browser-only sign-out control, and a provider-backed session inventory. A table gives direct queries but makes every storefront own revocation, expiry, and credential handling. A browser-only control cannot cover a phone or an old checkout tab. This example chooses the provider-backed inventory: the service asks for the account's sessions, makes one local decision, and sends explicit revocations.

The important trade-off is that the service owns the operator decision while Infrai owns session state. That keeps the handoff code small, but the caller must preserve the response envelope and distinguish a business rejection from transport failure. The client below decodes the envelope before inspecting status, honors `Retry-After` on 429, and retries reads only; the revoke call is given a caller-supplied `request_id` in the model for audit context while its API body remains limited to the documented `session_id` field.

## Verify the decision

The focused test uses three active sessions and keeps the checkout operator's current session. It expects the phone and tablet session ids, in source order, and no other ids:

```bash
pytest -q
```

The script needs a reachable Infrai account and `INFRAI_API_KEY`. The test is offline and exercises the business decision without making an HTTP request.

## Architecture record

Decision: use a typed service boundary around session inventory and explicit revocation. The boundary returns `SessionInventory`, while `InfraiSessionClient` is the only class that knows request paths, the bearer header, envelope decoding, and retry timing. This makes the storefront workflow readable and leaves a single place to review auth calls.

The sample is intentionally an application-shaped entry point, not a general SDK. Add checkout persistence around `OrderHandoff` when the storefront needs it; this repository only demonstrates the active-session decision.

## License

MIT

## Before this ships: Storefront Active Session Handoff

That's the minimal version. Before running this for real: The details below apply to Storefront Active Session Handoff.

**Account & key**

**Storefront Active Session Handoff:** Create a key at the [Infrai console](https://infrai.cc) — one wallet for AI, email, storage and more, each a plain REST call. Managing credit and limits: https://docs.infrai.cc.
