"""Search criteria: what the LLM may propose, and how the backend validates and merges it."""

import re
from datetime import date
from decimal import Decimal
from typing import Literal

from agentcore.guardrails import AgentOutput
from pydantic import BaseModel, Field, field_validator

from app.core.enums import ListingType, PropertyType
from app.utils.text import normalize_persian

UNITS = {
    "one": Decimal(1), "toman": Decimal(1), "rial": Decimal("0.1"), "thousand": Decimal(10**3),
    "million": Decimal(10**6), "billion": Decimal(10**9),
}
# A smaller toman amount almost certainly means the unit was lost ("8" instead of 8 billion).
MINIMUMS = {"price": 50_000_000, "deposit": 1_000_000, "rent": 100_000}
APPROXIMATE_MARGIN = Decimal("0.10")
MONEY_FIELDS = ("min_price", "max_price", "min_deposit", "max_deposit", "min_rent", "max_rent")
PLAIN_FIELDS = (
    "min_area", "max_area", "min_bedrooms", "min_bathrooms", "max_building_age", "min_floor", "max_floor",
    "parking", "elevator", "storage",
)
QUESTIONS = ("transaction", "location", "budget", "bedrooms")

_NO_PREFERENCE = re.compile(
    r"فرق[یي]?\s*(نمی|نداره|ندارد)|هر\s?کدا?و?م|هر\s?دو|جفتش|هم\s+خرید\s+هم|هم\s+اجاره\s+هم|مهم\s*نیست|"
    r"\b(either|both|any)\b", re.I,
)
_SALE_CUE = re.compile(r"خرید|بخر|می[\u200c ]?خر|خریدار|فروشی|\b(buy|buying|purchase|sale)\b", re.I)
_RENT_CUE = re.compile(r"اجاره|رهن|کرایه|مستاجر|مستأجر|\b(rent|rental|lease)\b", re.I)


class Money(BaseModel):
    value: float = Field(ge=0, le=10**13, allow_inf_nan=False)
    unit: Literal["one", "toman", "rial", "thousand", "million", "billion"]
    approximate: bool = False


class Updates(BaseModel):
    """Only what the latest message says. Absent means unchanged."""

    transaction: ListingType | None = None
    city: str | None = Field(default=None, max_length=100)
    districts: list[str] = Field(default_factory=list, max_length=10)
    property_types: list[PropertyType] = Field(default_factory=list, max_length=7)
    currency: Literal["IRT", "USD", "AED", "EUR"] | None = None
    min_price: Money | None = None
    max_price: Money | None = None
    min_deposit: Money | None = None
    max_deposit: Money | None = None
    min_rent: Money | None = None
    max_rent: Money | None = None
    min_area: float | None = Field(default=None, gt=0, le=10**6)
    max_area: float | None = Field(default=None, gt=0, le=10**6)
    area_approximate: bool | None = None
    min_bedrooms: int | None = Field(default=None, ge=0, le=20)
    min_bathrooms: int | None = Field(default=None, ge=0, le=20)
    max_building_age: int | None = Field(default=None, ge=0, le=100)
    min_floor: int | None = Field(default=None, ge=-5, le=200)
    max_floor: int | None = Field(default=None, ge=-5, le=200)
    parking: bool | None = None
    elevator: bool | None = None
    storage: bool | None = None
    features: list[str] = Field(default_factory=list, max_length=10)

    @field_validator("districts", "property_types", "features", mode="before")
    @classmethod
    def null_is_empty(cls, value):
        return [] if value is None else value


class Extraction(AgentOutput):
    """The LLM's reading of one message. `answer` is its proposed clarification question."""

    updates: Updates = Field(default_factory=Updates)
    clear: list[str] = Field(default_factory=list)  # criteria the customer withdrew
    no_preference: list[str] = Field(default_factory=list)  # questions answered with "any"
    ask: str | None = None  # which missing item `answer` asks about
    show_results: bool = False
    show_more: bool = False
    reset: bool = False
    needs_manager: bool = False
    property_code: str | None = Field(default=None, max_length=32)

    @field_validator("updates", mode="before")
    @classmethod
    def null_updates(cls, value):
        return {} if value is None else value

    @field_validator("clear", "no_preference", mode="before")
    @classmethod
    def null_list(cls, value):
        return [] if value is None else value


def guard_transaction(message: str, reading: Extraction) -> Extraction:
    """Buy or rent must come from the customer's own words, never from the model's guess."""
    text = normalize_persian(message)
    cues = {kind for kind, cue in ((ListingType.SALE, _SALE_CUE), (ListingType.RENT, _RENT_CUE)) if cue.search(text)}
    proposed = reading.updates.transaction
    either = len(cues) == 2 and bool(_NO_PREFERENCE.search(text))
    if proposed is None and not either:
        return reading
    if either or proposed not in cues:
        updates = reading.updates.model_copy(update={"transaction": None})
        no_preference = list(reading.no_preference)
        if either:
            no_preference = list(dict.fromkeys([*no_preference, "transaction"]))
        return reading.model_copy(update={"updates": updates, "no_preference": no_preference})
    return reading


def _amount(money: Money, field: str, currency: str) -> tuple[int | None, bool]:
    """Return (amount, ambiguous). IRT amounts are in toman."""
    amount = Decimal(str(money.value)) * UNITS[money.unit]
    kind = field.split("_")[1]
    if amount == 0 and kind == "price":
        return None, True
    if currency == "IRT" and amount != 0 and amount < MINIMUMS[kind]:
        return None, True
    if money.approximate:
        amount *= 1 + APPROXIMATE_MARGIN if field.startswith("max_") else 1 - APPROXIMATE_MARGIN
    return int(amount), False


def apply(current: dict, reading: Extraction) -> tuple[dict, bool]:
    """Merge one message into the saved criteria. Returns (criteria, some amount was ambiguous)."""
    criteria = {} if reading.reset else dict(current)
    updates = reading.updates
    for name in reading.clear:
        criteria.pop(name, None)
        if name == "budget":
            for field in MONEY_FIELDS:
                criteria.pop(field, None)
    switched = updates.transaction and criteria.get("transaction") not in (None, updates.transaction.value)
    recurrency = updates.currency and criteria.get("currency", "IRT") != updates.currency
    if switched or recurrency:  # an old budget means nothing for another transaction type or currency
        for field in MONEY_FIELDS:
            criteria.pop(field, None)
    if updates.transaction:
        criteria["transaction"] = updates.transaction.value
    if updates.currency:
        criteria["currency"] = updates.currency
    if updates.city and updates.city.strip():
        city = updates.city.strip()
        if criteria.get("city") not in (None, city) and not updates.districts:
            criteria.pop("districts", None)
        criteria["city"] = city
    for name in ("districts", "features"):
        values = [v.strip()[:100] for v in getattr(updates, name) if v.strip()]
        if values:
            criteria[name] = values
    if updates.property_types:
        criteria["property_types"] = [t.value for t in updates.property_types]

    ambiguous = False
    changed: dict = {}
    for field in MONEY_FIELDS:
        if (money := getattr(updates, field)) is not None:
            amount, unclear = _amount(money, field, criteria.get("currency", "IRT"))
            ambiguous |= unclear
            if amount is not None:
                changed[field] = amount
    for field in PLAIN_FIELDS:
        if (value := getattr(updates, field)) is not None:
            if updates.area_approximate and field in ("min_area", "max_area"):
                value = round(value * (1.1 if field == "max_area" else 0.9), 2)
            changed[field] = value
    criteria.update(changed)
    for low, high in (("min_price", "max_price"), ("min_deposit", "max_deposit"), ("min_rent", "max_rent"),
                      ("min_area", "max_area"), ("min_floor", "max_floor")):
        if low in criteria and high in criteria and criteria[low] > criteria[high]:
            criteria.pop(high if low in changed and high not in changed else low)  # the newer bound wins
    return criteria, ambiguous


def next_question(criteria: dict, asked: list[str]) -> str | None:
    """The next thing worth asking, or None when it is time to search. Only `transaction` repeats."""
    if "transaction" not in criteria:
        return "transaction"
    have = {
        "location": bool(criteria.get("city") or criteria.get("districts")),
        "budget": any(field in criteria for field in MONEY_FIELDS),
        "bedrooms": "min_bedrooms" in criteria
        or bool(set(criteria.get("property_types", [])) & {"land", "shop", "office"}),
    }
    return next((name for name in QUESTIONS[1:] if not have[name] and name not in asked), None)


def jalali_year(today: date | None = None) -> int:
    today = today or date.today()
    return today.year - (621 if (today.month, today.day) >= (3, 21) else 622)
