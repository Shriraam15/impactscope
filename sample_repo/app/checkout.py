from app.billing import calculate_total


def process_order(order_id: int, subtotal: float, discount_percent: float = 0.0) -> dict:
    total = calculate_total(subtotal, discount_percent)
    return {
        "order_id": order_id,
        "subtotal": subtotal,
        "total": total,
        "status": "CONFIRMED",
    }