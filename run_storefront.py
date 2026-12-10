from __future__ import annotations

import argparse

from src.session_service import (
    BuyerUpdate,
    InfraiSessionClient,
    OrderHandoff,
    SellerAsset,
    SessionInventory,
    api_key_from_environment,
    select_other_sessions,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Review active checkout sessions")
    parser.add_argument("user_id")
    parser.add_argument("--keep-session", required=True)
    args = parser.parse_args()
    client = InfraiSessionClient(api_key_from_environment())
    inventory = SessionInventory(
        user_id=args.user_id,
        asset=SellerAsset("demo-sku", "Storefront item"),
        buyer_update=BuyerUpdate("demo-order", "Buyer confirmed the address"),
        handoff=OrderHandoff("demo-order", "fulfillment"),
        sessions=client.list_sessions(args.user_id),
    )
    others = select_other_sessions(inventory, args.keep_session)
    for session in others:
        client.revoke_session(session.session_id)
    print(f"Kept {args.keep_session}; signed out {len(others)} other session(s).")


if __name__ == "__main__":
    main()
