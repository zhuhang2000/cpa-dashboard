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


@dataclass(frozen=True)
class Gift:
    name: str
    art: str
    reward: Credit | ModelDiscount | RechargeMatch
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
        Gift("圣诞袜", "stocking", Credit("5.88"), "愿你醒来时，袜子里装满好消息。"),
        Gift("驯鹿充值优惠券", "reindeer", RechargeMatch(50)),
        Gift("平安夜苹果", "apple", Credit("5.20"), "愿你今晚平安喜乐，安心下班。"),
        Gift("圣诞大礼包", "present", Credit("12.25"), "圣诞快乐，愿新的一年也有写不完的好点子。"),
    ),
)

EVENTS = {event.id: event for event in (CHRISTMAS,)}


def get_event(event_id):
    if event_id not in EVENTS:
        raise ApiError(404, "活动不存在")
    return EVENTS[event_id]
