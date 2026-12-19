"""Model prices, pricing rules and the catalog shown to users and administrators."""

import re

from core.constants import DAY_MS
from core.db import get_setting, now_ms, set_setting, transaction

MICRO = 1000000
PER_MILLION = 1000000.0
CACHE_READ_RATIO = 0.1
CACHE_WRITE_RATIO = 1.25


# ---- Shared ----


class Price:
    """Per-million-token prices. `tiers` holds (threshold, Price) long-context prices from CPA
    Manager Plus: a request whose input, cache included, exceeds a threshold is priced wholly at
    the highest such tier."""

    __slots__ = ("input", "output", "cache_read", "cache_write", "tiers")

    def __init__(self, input_price, output_price, cache_read=None, cache_write=None, tiers=()):
        self.input = input_price
        self.output = output_price
        self.cache_read = input_price * CACHE_READ_RATIO if cache_read is None else cache_read
        self.cache_write = input_price * CACHE_WRITE_RATIO if cache_write is None else cache_write
        self.tiers = tuple(sorted(tiers, key=lambda tier: tier[0]))

    def scaled(self, factor):
        return Price(
            self.input * factor,
            self.output * factor,
            self.cache_read * factor,
            self.cache_write * factor,
            [(threshold, tier.scaled(factor)) for threshold, tier in self.tiers],
        )

    def as_dict(self):
        return {
            **self._rates(),
            "tiers": [{"threshold": threshold, **tier._rates()} for threshold, tier in self.tiers],
        }

    def _rates(self):
        return {
            "input": round(self.input, 6),
            "output": round(self.output, 6),
            "cache_read": round(self.cache_read, 6),
            "cache_write": round(self.cache_write, 6),
        }

    def cost_micro(self, uncached_input, cache_read, cache_write, output):
        price = self
        for threshold, tier in self.tiers:
            if uncached_input + cache_read + cache_write > threshold:
                price = tier
        cost = (
            uncached_input * price.input
            + cache_read * price.cache_read
            + cache_write * price.cache_write
            + output * price.output
        ) / PER_MILLION
        return int(round(cost * MICRO))


def _model_candidates(model):
    short = model.rsplit("/", 1)[-1]
    seen = []
    for name in (
        model,
        model.lower(),
        re.sub(r"\(.*\)$", "", model).strip(),
        short,
        short.lower(),
    ):
        if name and name not in seen:
            seen.append(name)
    return seen


def _lookup(candidates, exact, lower):
    for name in candidates:
        value = exact.get(name)
        if value is None:
            value = lower.get(name.lower())
        if value is not None:
            return value
    return None


class PriceBook:
    """Resolve selling prices from official CPAMP prices and optional per-model discounts."""

    def __init__(self, discounts, cpamp_prices):
        self.discounts = discounts
        self.discounts_lower = {k.lower(): v for k, v in discounts.items()}
        self.cpamp = cpamp_prices
        self.cpamp_lower = {k.lower(): v for k, v in self.cpamp.items()}

    def quote(self, model, user_discount=None):
        """Return the selling price, source, official price and effective discount."""
        candidates = _model_candidates(model)
        official = _lookup(candidates, self.cpamp, self.cpamp_lower)
        if official is None:
            return None, "none", None, None
        discount = _lookup(candidates, self.discounts, self.discounts_lower)
        if discount is None or discount >= 1:
            discount = user_discount
        elif user_discount is not None:
            discount = min(discount, user_discount)
        if discount is None:
            return official, "cpamp", official, None
        return official.scaled(discount), "discount", official, discount

    def resolve(self, model, user_discount=None):
        """Return the price and source used for billing."""
        return self.quote(model, user_discount)[:2]


def _load_catalog(conn, cpamp_prices):
    discounts, notes = {}, {}
    for model, discount, note in conn.execute("SELECT model, discount, note FROM model_prices"):
        if discount is not None:
            discounts[model] = discount
        if note:
            notes[model] = note
    hidden = set(get_setting(conn, "hidden_models", []) or [])
    return PriceBook(discounts, cpamp_prices), notes, hidden


# ---- User operations ----


def list_prices(conn, cpamp_prices, currency_symbol, user_discount=None):
    book, notes, hidden = _load_catalog(conn, cpamp_prices)
    since = now_ms() - 30 * DAY_MS
    models = set(cpamp_prices)
    models.update(
        row[0]
        for row in conn.execute(
            "SELECT model FROM seen_models WHERE last_seen_ms >= ? AND model != 'unknown'", (since,)
        )
    )
    items = []
    for model in sorted(models, key=str.lower):
        if model in hidden:
            continue
        price, source, official, discount = book.quote(model, user_discount)
        if price is None:
            continue
        item = price.as_dict()
        item.update(
            model=model,
            note=notes.get(model, ""),
            source=source,
            discount=discount,
            # The page shows this struck through next to the discounted price.
            official=official.as_dict() if discount is not None else None,
        )
        items.append(item)
    return {"items": items, "currency_symbol": currency_symbol}


# ---- Administrator operations ----


def admin_list_prices(conn, cpamp_prices):
    book, notes, hidden = _load_catalog(conn, cpamp_prices)
    seen = {r["model"]: r for r in conn.execute("SELECT * FROM seen_models")}
    items = []
    for model in sorted(set(seen) | set(cpamp_prices), key=str.lower):
        price, source, official, discount = book.quote(model)
        usage = seen.get(model)
        items.append(
            {
                "model": model,
                "source": source,
                "price": price.as_dict() if price else None,
                "cpamp": official.as_dict() if official else None,
                "discount": discount,
                "note": notes.get(model, ""),
                "hidden": model in hidden,
                "last_seen_ms": usage["last_seen_ms"] if usage else None,
                "calls": usage["calls"] if usage else 0,
            }
        )
    return {"items": items, "cpamp_models": len(cpamp_prices)}


def upsert_price(conn, data):
    model = data["model"]
    discount = data.get("discount")
    note = data.get("note") or None
    now = now_ms()
    with transaction(conn):
        if discount is None and note is None:
            conn.execute("DELETE FROM model_prices WHERE model = ?", (model,))
        else:
            conn.execute(
                "INSERT INTO model_prices "
                "(model, input_price, output_price, cache_read_price, cache_write_price, "
                "discount, note, updated_at) VALUES (?, 0, 0, NULL, NULL, ?, ?, ?) "
                "ON CONFLICT(model) DO UPDATE SET input_price = 0, output_price = 0, "
                "cache_read_price = NULL, cache_write_price = NULL, "
                "discount = excluded.discount, note = excluded.note, "
                "updated_at = excluded.updated_at",
                (model, discount, note, now),
            )
    return {"ok": True}


def set_discounts(conn, data):
    models = list(dict.fromkeys(data.get("models") or []))
    if not models:
        return {"updated": 0}
    discount = data.get("discount")
    now = now_ms()
    with transaction(conn):
        if discount is None:
            placeholders = ", ".join("?" * len(models))
            conn.execute(
                f"UPDATE model_prices SET discount = NULL, updated_at = ? "
                f"WHERE model IN ({placeholders})",
                [now, *models],
            )
            conn.execute(
                f"DELETE FROM model_prices WHERE model IN ({placeholders}) "
                "AND discount IS NULL AND (note IS NULL OR note = '')",
                models,
            )
        else:
            conn.executemany(
                "INSERT INTO model_prices "
                "(model, input_price, output_price, cache_read_price, cache_write_price, "
                "discount, updated_at) VALUES (?, 0, 0, NULL, NULL, ?, ?) "
                "ON CONFLICT(model) DO UPDATE SET input_price = 0, output_price = 0, "
                "cache_read_price = NULL, cache_write_price = NULL, "
                "discount = excluded.discount, updated_at = excluded.updated_at",
                [(model, discount, now) for model in models],
            )
    return {"updated": len(models)}


def set_visibility(conn, data):
    model = data["model"]
    with transaction(conn):
        hidden = set(get_setting(conn, "hidden_models", []) or [])
        if data.get("hidden"):
            hidden.add(model)
        else:
            hidden.discard(model)
        set_setting(conn, "hidden_models", sorted(hidden))
    return {"ok": True}


# ---- Sync worker and CLI ----


def build_price_book(conn, cpamp_prices):
    discounts = dict(
        conn.execute("SELECT model, discount FROM model_prices WHERE discount IS NOT NULL")
    )
    return PriceBook(discounts, cpamp_prices)


def prices_from_external(raw):
    """Convert adapter records into prices without opening the external database."""
    return {model: _external_price(value) for model, value in raw.items()}


def _external_price(value):
    return Price(
        value["input"],
        value["output"],
        value["cache_read"],
        value["cache_write"],
        [(tier["threshold"], _external_price(tier)) for tier in value.get("tiers", ())],
    )


def touch_model(conn, model, last_ms, calls):
    """Record model sightings inside the caller's usage-sync transaction."""
    if not model:
        return
    conn.execute(
        "INSERT OR IGNORE INTO seen_models (model, last_seen_ms, calls) VALUES (?, ?, 0)",
        (model, last_ms or 0),
    )
    conn.execute(
        "UPDATE seen_models SET last_seen_ms = MAX(last_seen_ms, ?), calls = calls + ? "
        "WHERE model = ?",
        (last_ms or 0, calls, model),
    )
