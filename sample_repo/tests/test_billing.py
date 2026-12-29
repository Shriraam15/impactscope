import pytest
from app.billing import apply_discount, calculate_tax, calculate_total


def test_calculate_tax():
    assert calculate_tax(100, 0.18) == 18.0


def test_calculate_tax_negative():
    with pytest.raises(ValueError):
        calculate_tax(-10)


def test_apply_discount():
    assert apply_discount(200, 10) == 180.0


def test_calculate_total():
    assert calculate_total(100, discount_percent=10, tax_rate=0.10) == 99.0