"""Regression tests for the Telegram assistant and staff controls.

Real dispatcher, handlers, services and PostgreSQL. ONLY the Telegram Bot API and the LLM are fake.
DESTROYS all tables in TEST_DATABASE_URL.
"""

import json
from datetime import UTC, datetime
from decimal import Decimal

import pytest
from agentcore.errors import ProviderError, ProviderNotConfigured
from agentcore.llm import LLMResponse
from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.types import Chat, PhotoSize, Update
from aiogram.types import Message as TgMessage
from sqlalchemy import select, text
from sqlalchemy.engine import make_url

from app.core.config import get_settings
from app.core.permissions import DEFAULT_ROLE_PERMISSIONS
from app.db.registry import Base
from app.db.session import get_engine, get_session_factory
from app.integrations.telegram.handlers import build_dispatcher
from app.modules.ai.models import PendingQuestion
from app.modules.assistant import presenter, service
from app.modules.assistant.models import PropertySearch
from app.modules.clients.models import Client, ClientRequirement
from app.modules.conversations.models import Conversation
from app.modules.leads.models import Lead
from app.modules.properties.models import Property
from app.modules.users.models import Role, User
from tests.conftest import TEST_DATABASE_URL

pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not TEST_DATABASE_URL, reason="TEST_DATABASE_URL not set"),
]

CUSTOMER, MANAGER, AGENT = 501, 900, 901


class FakeTelegram(BaseSession):
    def __init__(self):
        super().__init__()
        self.sent: list[dict] = []
        self.next_id = 1000

    async def make_request(self, bot, method, timeout=None):
        name = type(method).__name__
        if name not in ("SendMessage", "SendPhoto"):
            if name == "AnswerCallbackQuery" and method.text:
                self.sent.append({"chat": 0, "text": method.text, "markup": None, "id": 0})
            return True
        self.next_id += 1
        body = method.text if name == "SendMessage" else method.caption
        self.sent.append({"chat": int(method.chat_id), "text": body, "markup": method.reply_markup, "id": self.next_id})
        photo = [PhotoSize(file_id="f", file_unique_id="u", width=1, height=1)] if name == "SendPhoto" else None
        return TgMessage(message_id=self.next_id, date=datetime.now(UTC), chat=Chat(id=method.chat_id, type="private"),
                         photo=photo)

    async def close(self):
        pass

    async def stream_content(self, *args, **kwargs):  # pragma: no cover - never downloads
        yield b""


class ScriptedLLM:
    def __init__(self):
        self.queue: list = []
        self.calls: list[str] = []

    def say(self, *, confidence=0.9, **fields):
        self.queue.append({"answer": "-", "confidence": confidence, **fields})

    async def generate(self, messages, *, json_mode=False):
        self.calls.append("\n".join(m.content for m in messages))
        assert self.queue, "the assistant called the LLM unexpectedly"
        item = self.queue.pop(0)
        if callable(item):
            item = await item()
        if isinstance(item, Exception):
            raise item
        return LLMResponse(json.dumps(item, ensure_ascii=False), "fake", 1, 1)


async def _seed():
    assert "test" in (make_url(get_settings().database_url).database or ""), "database name must contain 'test'"
    async with get_engine().begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with get_session_factory()() as session:
        roles = {n: Role(name=n, permissions=p) for n, p in DEFAULT_ROLE_PERMISSIONS.items()}
        session.add(User(email="agent@example.test", full_name="agent", hashed_password="x", roles=[roles["agent"]],
                         telegram_user_id=AGENT, telegram_chat_id=AGENT))
        session.add(roles["manager"])

        def home(code, price, **extra):
            data = dict(code=code, title=f"آپارتمان {code}", listing_type="sale", property_type="apartment",
                        status="available", sale_price=Decimal(price), city="تهران", district="تهرانپارس",
                        bedrooms=2, area_sqm=Decimal(90))
            session.add(Property(**{**data, **extra}))

        home("A1", 6_000_000_000)
        home("A2", 7_500_000_000)
        home("PRICEY", 12_000_000_000)
        home("SOLD", 5_000_000_000, status="sold")
        home("RENT1", 0, listing_type="rent", sale_price=None, deposit_amount=Decimal(500_000_000),
             monthly_rent=Decimal(10_000_000))
        await session.commit()


class World:
    def __init__(self, portal):
        self.portal = portal
        self.telegram, self.llm = FakeTelegram(), ScriptedLLM()
        self.bot = Bot("1:test", session=self.telegram, default=DefaultBotProperties(parse_mode="HTML"))
        self.dispatcher = build_dispatcher()
        self.update_id = self.message_id = 0

    def _feed(self, payload: dict, update_id=None) -> list[dict]:
        self.update_id += 1
        start = len(self.telegram.sent)
        update = Update.model_validate({"update_id": update_id or self.update_id, **payload}, context={"bot": self.bot})
        self.portal.call(self.dispatcher.feed_update, self.bot, update)
        return self.telegram.sent[start:]

    def send(self, body: str, user: int = CUSTOMER, *, reply_to: int | None = None, update_id=None) -> list[dict]:
        self.message_id += 1
        person = {"id": user, "is_bot": False, "first_name": f"u{user}"}
        chat = {"id": user, "type": "private"}
        message = {"message_id": self.message_id, "date": 0, "chat": chat, "from": person, "text": body}
        if body.startswith("/"):
            message["entities"] = [{"type": "bot_command", "offset": 0, "length": len(body.split()[0])}]
        if reply_to:
            message["reply_to_message"] = {"message_id": reply_to, "date": 0, "chat": chat}
        return self._feed({"message": message}, update_id)

    def press(self, data: str) -> list[dict]:
        person = {"id": CUSTOMER, "is_bot": False, "first_name": "c"}
        message = {"message_id": 1, "date": 0, "chat": {"id": CUSTOMER, "type": "private"}}
        return self._feed({"callback_query": {
            "id": "cb", "from": person, "chat_instance": "x", "data": data, "message": message}})

    def rows(self, model):
        async def load():
            async with get_session_factory()() as session:
                return list(await session.scalars(select(model)))

        return self.portal.call(load)

    def conversation(self) -> Conversation:
        return next(c for c in self.rows(Conversation) if c.external_chat_id == CUSTOMER)


@pytest.fixture
def world(client, monkeypatch):
    client.portal.call(_seed)
    w = World(client.portal)
    monkeypatch.setattr(service, "get_llm_provider", lambda: w.llm)
    monkeypatch.setattr(get_settings(), "manager_telegram_id", MANAGER)
    return w


def texts(sent, chat=CUSTOMER) -> str:
    return "\n".join(m["text"] for m in sent if m["chat"] == chat)


def notice(sent, chat=MANAGER) -> int:
    return next(m["id"] for m in sent if m["chat"] == chat)


def search_2br(world) -> list[dict]:
    world.llm.say(updates={"transaction": "sale", "city": "تهران", "districts": ["تهرانپارس"],
                           "max_price": {"value": 8, "unit": "billion"}, "min_bedrooms": 2})
    return world.send("آپارتمان دو خوابه برای خرید در تهرانپارس تا ۸ میلیارد")


def hand_off(world) -> int:
    world.llm.say(needs_manager=True)
    return notice(world.send("می‌تونم فردا بازدید کنم؟"))


# --- Conversation and search -------------------------------------------------------------------------


def test_start_welcomes_without_calling_the_llm(world):
    sent = world.send("/start")
    assert presenter.WELCOME in texts(sent)
    assert sent[-1]["markup"].keyboard[0][0].request_contact
    assert not world.llm.calls


def test_persian_multi_turn_keeps_context(world):
    world.llm.say(updates={"transaction": "sale"})
    assert presenter.QUESTIONS["location"] in texts(world.send("سلام، می‌خوام خونه بخرم"))
    world.llm.say(updates={"districts": ["تهرانپارس"]})
    assert presenter.QUESTIONS["budget"] in texts(world.send("تهرانپارس"))
    world.llm.say(updates={"max_price": {"value": 8, "unit": "billion"}})
    assert presenter.QUESTIONS["bedrooms"] in texts(world.send("تا ۸ میلیارد"))
    world.llm.say(updates={"min_bedrooms": 2})
    out = texts(world.send("دو خوابه"))
    assert "A1" in out and "A2" in out
    # The last LLM call saw the saved criteria and the earlier turns.
    assert "saved_criteria" in world.llm.calls[-1] and "تهرانپارس" in world.llm.calls[-1]
    assert "تا ۸ میلیارد" in world.llm.calls[-2] and "تهرانپارس" in world.llm.calls[-2]
    assert presenter.QUESTIONS["bedrooms"] in world.llm.calls[-1]  # history holds the last six messages
    [state] = world.rows(PropertySearch)
    assert state.criteria == {"transaction": "sale", "districts": ["تهرانپارس"], "max_price": 8_000_000_000,
                              "min_bedrooms": 2}


def test_results_come_only_from_matching_database_rows(world):
    out = texts(search_2br(world))
    assert "A1" in out and "۶٬۰۰۰٬۰۰۰٬۰۰۰" in out and "A2" in out
    assert not any(code in out for code in ("PRICEY", "SOLD", "RENT1"))
    [requirement] = world.rows(ClientRequirement)
    assert requirement.max_price == 8_000_000_000 and requirement.min_bedrooms == 2
    [lead] = world.rows(Lead)
    assert lead.budget_max == 8_000_000_000


def test_show_more_pages_and_rejects_a_stale_button(world):
    async def add():
        async with get_session_factory()() as session:
            session.add_all([Property(
                code=f"B{i}", title="x", listing_type="sale", property_type="apartment", status="available",
                sale_price=Decimal(7_000_000_000), city="تهران", district="تهرانپارس", bedrooms=2) for i in range(5)])
            await session.commit()

    world.portal.call(add)
    button = search_2br(world)[-1]["markup"].inline_keyboard[0][0].callback_data
    assert len(world.press(button)) == 2
    assert presenter.STALE_BUTTON in world.press(button)[0]["text"]


def test_property_code_lookup(world):
    world.llm.say(property_code="a2")
    assert "A2" in texts(world.send("کد a2 رو نشون بده"))


def test_the_model_cannot_guess_buy_or_rent(world):
    world.llm.say(updates={"transaction": "sale"})
    assert presenter.QUESTIONS["transaction"] in texts(world.send("یه خونه می‌خوام"))


def test_phone_numbers_are_not_sent_to_the_llm(world):
    world.llm.say(updates={"transaction": "sale"})
    world.send("می‌خوام بخرم، شماره من 09121234567")
    assert "09121234567" not in world.llm.calls[-1]


@pytest.mark.parametrize(("error", "reply"), [
    (ProviderError("boom"), presenter.TRY_LATER),
    (TimeoutError(), presenter.TRY_LATER),
    (ProviderNotConfigured("x"), presenter.RECEIVED),
])
def test_llm_failure_answers_the_customer_and_alerts_the_manager(world, error, reply):
    world.llm.queue.append(error)
    sent = world.send("می‌خوام بخرم")
    assert reply in texts(sent) and texts(sent, MANAGER)
    assert world.conversation().ai_enabled


def test_two_misses_in_a_row_hand_off(world):
    world.llm.say(confidence=0.1)
    assert presenter.NOT_UNDERSTOOD in texts(world.send("؟؟"))
    world.llm.say(confidence=0.1)
    assert presenter.HANDOFF in texts(world.send("!!"))
    assert not world.conversation().ai_enabled


def test_redelivered_update_is_ignored(world):
    world.send("/start", update_id=77)
    assert world.send("/start", update_id=77) == []


# --- Takeover, release and staff replies -------------------------------------------------------------


def test_handoff_silences_the_assistant_until_release(world):
    search_2br(world)
    alert = hand_off(world)
    assert not world.conversation().ai_enabled
    assert len(world.rows(PendingQuestion)) == 1
    calls = len(world.llm.calls)

    for body in ("هنوز منتظرم", "/start", "/cancel", "/help"):
        sent = world.send(body)
        assert texts(sent) == "" and body in texts(sent, MANAGER)
    assert len(world.llm.calls) == calls

    world.send("/release", MANAGER, reply_to=alert)
    assert world.conversation().ai_enabled
    world.llm.say(updates={"max_price": {"value": 13, "unit": "billion"}})
    assert "PRICEY" in texts(world.send("بودجه رو کن ۱۳ میلیارد"))  # district and bedrooms were kept


def test_staff_reply_reaches_the_customer_and_keeps_the_assistant_off(world):
    alert = hand_off(world)
    sent = world.send("بله، ساعت ۱۰ تشریف بیارید", MANAGER, reply_to=alert)
    assert texts(sent) == "بله، ساعت ۱۰ تشریف بیارید"
    assert not world.conversation().ai_enabled
    [question] = world.rows(PendingQuestion)
    assert question.status == "answered" and question.answer == "بله، ساعت ۱۰ تشریف بیارید"
    assert texts(world.send("ممنون")) == ""


def test_take_and_release_by_reply(world):
    world.llm.say(updates={"transaction": "sale"})
    world.send("می‌خوام بخرم")
    world.llm.say(needs_manager=True)
    alert = notice(world.send("کمیسیون چقدره؟"))
    world.send("/release", MANAGER, reply_to=alert)
    world.send("/take", MANAGER, reply_to=alert)
    assert not world.conversation().ai_enabled
    assert texts(world.send("الو")) == ""
    world.send("/release", MANAGER, reply_to=alert)
    assert world.conversation().ai_enabled


def test_close_stops_the_assistant(world):
    alert = hand_off(world)
    world.send("/close", MANAGER, reply_to=alert)
    conversation = world.conversation()
    assert conversation.status == "closed" and not conversation.ai_enabled


def test_takeover_while_the_model_is_working_suppresses_the_reply(world):
    async def staff_takes_over():
        async with get_session_factory()() as session:
            conversation = await session.scalar(select(Conversation))
            conversation.ai_enabled = False
            await session.commit()
        return {"answer": "-", "confidence": 0.9, "updates": {"transaction": "sale"}}

    world.llm.queue.append(staff_takes_over)
    assert world.send("می‌خوام بخرم") == []


def test_pending_lists_escalations_that_can_be_answered(world):
    hand_off(world)
    sent = world.send("/pending", MANAGER)
    world.send("سلام از مدیر", MANAGER, reply_to=notice(sent))
    assert world.telegram.sent[-2]["chat"] == CUSTOMER


def test_unassigned_agent_cannot_take_over_a_managers_conversation(world):
    async def link():
        async with get_session_factory()() as session:
            conversation = await session.scalar(select(Conversation))
            from app.modules.assistant.models import StaffMessage

            session.add(StaffMessage(chat_id=AGENT, message_id=5, conversation_id=conversation.id))
            await session.commit()

    hand_off(world)
    world.portal.call(link)
    assert "دسترسی" in texts(world.send("/release", AGENT, reply_to=5), AGENT)
    assert not world.conversation().ai_enabled


def test_a_customer_cannot_use_staff_commands(world):
    alert = hand_off(world)
    world.llm.say(needs_manager=True)
    world.send("/release", 502, reply_to=alert)
    assert not world.conversation().ai_enabled
    assert any(c.telegram_user_id == 502 for c in world.rows(Client))
