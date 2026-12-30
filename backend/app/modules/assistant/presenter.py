"""Every customer-facing sentence about listings is built here, from database fields only."""

import html
import re

from app.core.enums import ListingType
from app.integrations.telegram.service import property_card
from app.modules.properties.models import Property

PAGE_SIZE = 5
_FA = str.maketrans("0123456789,.", "۰۱۲۳۴۵۶۷۸۹٬٫")

WELCOME = (
    "سلام! به مشاور املاک خوش آمدید.\n"
    "هر ملکی که دنبالش هستید را به زبان خودتان بنویسید؛ مثلاً:\n"
    "«آپارتمان دو خوابه برای خرید در تهرانپارس تا ۸ میلیارد»"
)
HELP = (
    "ملک موردنظرتان را بنویسید: خرید یا اجاره، محله، بودجه، تعداد خواب و هر ویژگی دیگر.\n"
    "برای تغییر، فقط بنویسید (مثلاً «بودجه رو کن ۱۰ میلیارد»).\n"
    "سؤال دیگری دارید؟ بپرسید تا برای مدیر دفتر بفرستیم.\n"
    "/cancel جست‌وجوی فعلی را پاک می‌کند."
)
CANCELLED = "جست‌وجوی قبلی پاک شد. هر وقت خواستید ملک موردنظرتان را بنویسید."
HANDOFF = "این مورد را همکاران ما پیگیری می‌کنند. پیام شما ثبت شد و پاسخ همین‌جا برایتان ارسال می‌شود."
CONTACT_SAVED = "شماره شما ثبت شد. ممنون."
CONTACT_NOT_OWN = "برای ثبت شماره، لطفاً شماره خودتان را با دکمه «ارسال شماره تماس» بفرستید."
CONTACT_BUTTON = "ارسال شماره تماس"
GREETING = "سلام! خوش اومدید."
NOT_UNDERSTOOD = "متوجه منظورتان نشدم. ممکن است کمی واضح‌تر بنویسید؟"
AMBIGUOUS_AMOUNT = "مبلغ را دقیق متوجه نشدم. لطفاً با واحد بنویسید (مثلاً «۸ میلیارد تومان»)."
TRY_LATER = "الان نتوانستم پیام شما را بررسی کنم. لطفاً چند دقیقه دیگر دوباره بفرستید."
RECEIVED = "پیام شما دریافت شد. همکاران ما به‌زودی پاسخ می‌دهند."
TEXT_ONLY = "فعلاً فقط پیام متنی را می‌توانم بررسی کنم. پیام شما برای همکاران ما ثبت شد."
NO_RESULTS = "متأسفانه با این مشخصات ملک موجودی پیدا نشد. می‌توانید بودجه، محله یا شرایط دیگر را تغییر دهید."
NO_MORE = "نتیجه دیگری برای نمایش نیست."
STALE_BUTTON = "این دکمه مربوط به نتایج قبلی است."
CODE_NOT_FOUND = "ملک موجودی با این کد پیدا نشد."
FAILURE = "مشکلی پیش آمد. لطفاً کمی بعد دوباره تلاش کنید."

QUESTIONS = {
    "transaction": "برای خرید می‌خواهید یا اجاره؟",
    "location": "کدام شهر یا محله را در نظر دارید؟",
    "budget": "حدود بودجه‌تان چقدر است؟",
    "bedrooms": "چند خوابه مدنظرتان است؟",
}
RENT_BUDGET = "برای رهن و اجاره حدوداً چه بودجه‌ای دارید؟"
CURRENCIES = {"IRT": "تومان", "IRR": "ریال", "USD": "دلار", "AED": "درهم", "EUR": "یورو"}
TYPES = {
    "apartment": "آپارتمان", "villa": "ویلا", "land": "زمین", "office": "دفتر کار", "shop": "مغازه",
    "old_building": "کلنگی", "other": "سایر",
}


def fa(value) -> str:
    return f"{value:,}".translate(_FA)


def question_text(field: str, criteria: dict, proposed: str, proposed_field: str | None) -> str:
    """Use the LLM's wording only if it asks the right thing and cannot smuggle in facts."""
    text = proposed.strip()
    if (
        proposed_field == field and 3 < len(text) <= 200 and text.endswith(("؟", "?"))
        and not re.search(r"\d|http|www|@|\n", text)
    ):
        return text
    if field == "budget" and criteria.get("transaction") == ListingType.RENT:
        return RENT_BUDGET
    return QUESTIONS[field]


def _amount(value: int) -> str:
    for size, unit in ((10**9, "میلیارد"), (10**6, "میلیون")):
        if value >= size:
            number = f"{value / size:,.3f}".rstrip("0").rstrip(".")
            return f"{number.translate(_FA)} {unit}"
    return fa(value)


def summary(criteria: dict) -> str:
    parts = [{"sale": "خرید", "rent": "رهن و اجاره"}[criteria["transaction"]]]
    parts += [TYPES[t] for t in criteria.get("property_types", [])]
    parts += [p for p in [criteria.get("city"), "، ".join(criteria.get("districts", []))] if p]
    for key, label in (
        ("min_price", "قیمت از"), ("max_price", "قیمت تا"), ("min_deposit", "رهن از"), ("max_deposit", "رهن تا"),
        ("min_rent", "اجاره از"), ("max_rent", "اجاره تا"),
    ):
        if key in criteria:
            parts.append(f"{label} {_amount(criteria[key])} {CURRENCIES[criteria.get('currency', 'IRT')]}")
    for key, template in (
        ("min_area", "متراژ از {}"), ("max_area", "متراژ تا {}"), ("min_bedrooms", "حداقل {} خواب"),
        ("min_bathrooms", "حداقل {} سرویس"),
        ("max_building_age", "حداکثر {} سال ساخت"), ("min_floor", "طبقه از {}"), ("max_floor", "طبقه تا {}"),
    ):
        if key in criteria:
            parts.append(template.format(fa(round(criteria[key]))))
    parts += [label for key, label in (("parking", "پارکینگ"), ("elevator", "آسانسور"), ("storage", "انباری"))
              if criteria.get(key)]
    parts += criteria.get("features", [])
    return html.escape(" · ".join(parts))


def card(prop: Property, features: list[tuple[str, str | None]], limit: int) -> str:
    """Existing property card plus the other stored facts, kept under `limit` without cutting a tag."""
    text = property_card(prop)
    lines = [f"نوع: {TYPES[prop.property_type]}"]
    if prop.bathrooms is not None:
        lines.append(f"سرویس بهداشتی: {fa(prop.bathrooms)}")
    if prop.floor is not None:
        lines.append(f"طبقه: {fa(prop.floor)}")
    if prop.build_year_jalali:
        lines.append(f"سال ساخت: {str(prop.build_year_jalali).translate(_FA)}")
    amenities = [label for present, label in (
        (prop.parking_spaces > 0, "پارکینگ"), (prop.has_elevator, "آسانسور"), (prop.has_storage, "انباری"),
    ) if present]
    if amenities:
        lines.append("امکانات: " + "، ".join(amenities))
    lines += [html.escape(f"{key}: {value}" if value else key) for key, value in features]
    for line in lines:
        if len(text) + len(line) + 1 <= limit:
            text += "\n" + line
    room = limit - len(text) - 3  # blank line and ellipsis
    if prop.description and room > 40:
        description = prop.description.strip()
        piece = description[:room]
        while len(html.escape(piece)) > room:
            piece = piece[: int(len(piece) * 0.9)]
        text += "\n\n" + html.escape(piece) + ("…" if len(piece) < len(description) else "")
    return text


def split_text(text: str, size: int = 3500) -> list[str]:
    """Split plain text into Telegram-sized pieces, preferably at line breaks."""
    pieces = []
    while len(text) > size:
        cut = text.rfind("\n", 1, size)
        cut = cut if cut > 0 else size
        pieces.append(text[:cut])
        text = text[cut:].lstrip("\n")
    return [*pieces, text]
