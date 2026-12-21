from app.checkout import process_order


def test_process_order():
    result = process_order(1, subtotal=100, discount_percent=0)
    assert result["status"] == "CONFIRMED"
    assert result["total"] == 118.0