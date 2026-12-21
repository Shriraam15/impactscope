def format_message(recipient: str, body: str) -> str:
    return f"To: {recipient} | {body}"


def send_email(recipient: str, body: str) -> dict:
    message = format_message(recipient, body)
    return {"sent": True, "message": message}