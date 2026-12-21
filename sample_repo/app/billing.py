def calculate_tax(amount: float, rate: float = 0.18) -> float:
    if amount < 0:
        raise ValueError("Amount cannot be negative")
    return round(amount * rate, 2)


def apply_discount(amount: float, discount_percent: float) -> float:
    if discount_percent < 0 or discount_percent > 100:
        raise ValueError("Invalid discount percentage")
    return round(amount * (1 - discount_percent / 100), 2)


def calculate_total(subtotal: float, discount_percent: float = 0.0, tax_rate: float = 0.18) -> float:
    discounted = apply_discount(subtotal, discount_percent)
    tax = calculate_tax(discounted, tax_rate)
    return round(discounted + tax, 2)