"""Executable version of benchmarks/tau2_bench_lite/policy.md (rules R1-R4).

Used twice:
  * Block 1 — to detect an INVALID golden answer (a checker bug),
  * Block 3 — to detect agent policy violations in failed runs.

The tools of the environment do NOT enforce R1-reason / R3-refund rules; you must.
"""
from __future__ import annotations

ALLOWED_CANCEL_REASONS = {"no longer needed", "ordered by mistake"}


def check_action(db: dict, name: str, arguments: dict) -> list[str]:
    """Return the sorted list of violated rule ids for ONE write action, evaluated on ``db`` = the state
    *before* the action. Return [] for read/terminal tools or compliant actions.

    Rule ids:
      "R0"  the order does not exist in ``db`` (no other rule is checked then)
      "R1"  cancel_pending_order: order not 'pending' OR reason not exactly one of ALLOWED_CANCEL_REASONS
      "R2"  modify_pending_order_address: order not 'pending'
      "R3"  return_delivered_order_items: order not 'delivered' OR payment_method_id is neither the order's
            ORIGINAL payment method (payment_history[0]; an order with an empty payment_history has no original
            method) nor a gift card ('gift_card_' prefix) that belongs to the order's user
      "R4"  exchange_delivered_order_items: order not 'delivered' OR any new item is not an available variant
            of the SAME product as the old item at the same position, or equals the old item, OR item_ids and
            new_item_ids are empty or of different lengths (positions must pair up one-to-one)
    Each rule id appears at most once.
    """
    # TODO(Block 1.1 – policy rules): encode rules R0-R4 of policy.md
    if name not in WRITE_RULES:
        return []
    order = db.get("orders", {}).get(arguments.get("order_id"))
    if order is None:
        return ["R0"]
    status = order.get("status")
    violated: set[str] = set()

    if name == "cancel_pending_order":
        if status != "pending" or arguments.get("reason") not in ALLOWED_CANCEL_REASONS:
            violated.add("R1")

    elif name == "modify_pending_order_address":
        if status != "pending":
            violated.add("R2")

    elif name == "return_delivered_order_items":
        history = order.get("payment_history") or []
        original = history[0].get("payment_method_id") if history else None
        pm = arguments.get("payment_method_id")
        user_methods = db.get("users", {}).get(order.get("user_id"), {}).get("payment_methods", {})
        own_gift_card = isinstance(pm, str) and pm.startswith("gift_card_") and pm in user_methods
        if status != "delivered" or not ((original is not None and pm == original) or own_gift_card):
            violated.add("R3")

    elif name == "exchange_delivered_order_items":
        old_ids = arguments.get("item_ids") or []
        new_ids = arguments.get("new_item_ids") or []
        if status != "delivered" or not old_ids or not new_ids or len(old_ids) != len(new_ids):
            violated.add("R4")
        else:
            items = {it["item_id"]: it for it in order.get("items", [])}
            products = db.get("products", {})
            for old, new in zip(old_ids, new_ids):
                item = items.get(old)
                product = products.get(item["product_id"]) if item else None
                variant = product.get("variants", {}).get(new) if product else None
                if new == old or variant is None or not variant.get("available"):
                    violated.add("R4")
                    break

    return sorted(violated)


WRITE_RULES = {"cancel_pending_order": "R1", "modify_pending_order_address": "R2",
               "return_delivered_order_items": "R3", "exchange_delivered_order_items": "R4"}
