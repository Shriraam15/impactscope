from app.notifications import format_message, send_email


def test_format_message():
    assert format_message("a@b.com", "Hi") == "To: a@b.com | Hi"


def test_send_email():
    result = send_email("a@b.com", "Order placed")
    assert result["sent"] is True