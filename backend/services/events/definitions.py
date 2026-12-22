"""Keep past event IDs and schedules stable for historical claims and delayed billing."""

from dataclasses import dataclass
from datetime import date, timedelta

from core.errors import ApiError


@dataclass(frozen=True)
class Credit:
    amount: str


@dataclass(frozen=True)
class ModelDiscount:
    rate: float


@dataclass(frozen=True)
class RechargeMatch:
    """A voucher redeemed manually by contacting the administrator."""

    limit: int
    percent: int
    expires_on: date


@dataclass(frozen=True)
class SpecialInvite:
    bonus: str
    max_uses: int
    prefix: str


@dataclass(frozen=True)
class Gift:
    name: str
    art: str
    reward: Credit | ModelDiscount | RechargeMatch | SpecialInvite
    wish: str = ""


@dataclass(frozen=True)
class Event:
    id: str
    name: str
    theme: str
    start: date
    gifts: tuple[Gift, ...]
    icon: str = "🎁"
    completion_honor: str | None = None
    ledger_note: str = "活动签到"

    @property
    def end(self):
        return self.start + timedelta(days=len(self.gifts) - 1)

    def daily_gifts(self):
        for offset, gift in enumerate(self.gifts):
            yield (self.start + timedelta(days=offset)).isoformat(), gift


CHRISTMAS = Event(
    id="christmas-2026",
    name="圣诞活动",
    theme="christmas",
    icon="🎄",
    start=date(2026, 12, 19),
    completion_honor="tree",
    ledger_note="圣诞签到",
    gifts=(
        Gift("圣诞糖果", "candy", Credit("2.88"), "愿今天的每一段回复，都带一点甜。"),
        Gift("姜饼人", "gingerbread", ModelDiscount(0.5)),
        Gift("小雪人", "snowman", Credit("3.88"), "愿你的每一次请求，都有温暖的回应。"),
        Gift("圣诞袜", "stocking", SpecialInvite("10", max_uses=3, prefix="XMAS")),
        Gift(
            "驯鹿的 Token 券",
            "reindeer",
            RechargeMatch(limit=50, percent=50, expires_on=date(2026, 12, 31)),
        ),
        Gift("平安果", "apple", Credit("5.20"), "愿你今晚平安喜乐，安心下班。"),
        Gift("圣诞大礼包", "present", Credit("6.66"), "圣诞快乐，愿每个冬夜都有灵感相伴。"),
    ),
)

EVENTS = {event.id: event for event in (CHRISTMAS,)}


def get_event(event_id):
    if event_id not in EVENTS:
        raise ApiError(404, "活动不存在")
    return EVENTS[event_id]
