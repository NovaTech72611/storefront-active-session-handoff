from src.session_service import (
    BuyerUpdate,
    OrderHandoff,
    SellerAsset,
    Session,
    SessionInventory,
    select_other_sessions,
)


def test_checkout_operator_keeps_current_session_and_signs_out_others() -> None:
    inventory = SessionInventory(
        user_id="user_42",
        asset=SellerAsset("sku-7", "Canvas tote"),
        buyer_update=BuyerUpdate("order-9", "Address confirmed"),
        handoff=OrderHandoff("order-9", "packing bench"),
        sessions=(
            Session("web-current", "browser", "2026-10-27T09:00:00Z"),
            Session("phone-old", "phone", "2026-10-26T09:00:00Z"),
            Session("tablet-old", "tablet", "2026-10-25T09:00:00Z"),
        ),
    )

    selected = select_other_sessions(inventory, "web-current")

    assert [session.session_id for session in selected] == ["phone-old", "tablet-old"]
