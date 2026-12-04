"""Common checks for quantity, price, currency, and fee."""

from decimal import Decimal, InvalidOperation


KNOWN_CURRENCIES = {"USD", "EUR", "PLN", "CHF", "GBP"}


def _parse_decimal(value: str, *, decimal_comma: bool) -> Decimal | None:
    if decimal_comma:
        value = "".join(value.split()).replace(",", ".")
    try:
        number = Decimal(value)
    except InvalidOperation:
        return None
    if not number.is_finite():
        return None
    return number


def parse_amounts(
    quantity_text: str,
    price_text: str,
    currency: str,
    fee_text: str,
    *,
    decimal_comma: bool = False,
) -> tuple[Decimal, Decimal, Decimal] | str:
    quantity = _parse_decimal(quantity_text, decimal_comma=decimal_comma)
    if quantity is None:
        return "unparseable_number"
    if quantity <= 0:
        return "non_positive_quantity"

    price = _parse_decimal(price_text, decimal_comma=decimal_comma)
    if price is None:
        return "unparseable_number"
    if price <= 0:
        return "non_positive_price"

    if currency not in KNOWN_CURRENCIES:
        return "unknown_currency"

    fee = _parse_decimal(fee_text or "0", decimal_comma=decimal_comma)
    if fee is None:
        return "unparseable_number"

    return quantity, price, fee
