"""Integer micro-unit money conversions and input parsing."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from core.errors import ApiError

MICRO = 1000000


def to_micro(amount):
    try:
        value = Decimal(str(amount))
    except (InvalidOperation, ValueError):
        raise ValueError("invalid amount")
    if not value.is_finite():
        raise ValueError("invalid amount")
    return int((value * MICRO).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def money(micro):
    return round((micro or 0) / MICRO, 6)


def parse_money(value, field="金额", minimum=None, maximum=None):
    if value is None or value == "":
        raise ApiError(400, "请填写%s" % field)
    try:
        micro = to_micro(value)
    except ValueError:
        raise ApiError(400, "%s格式不正确" % field)
    if micro == 0:
        raise ApiError(400, "%s不能为 0" % field)
    if minimum is not None and micro < to_micro(minimum):
        raise ApiError(400, "%s不能小于 %s" % (field, minimum))
    if maximum is not None and micro > to_micro(maximum):
        raise ApiError(400, "%s不能大于 %s" % (field, maximum))
    return micro
