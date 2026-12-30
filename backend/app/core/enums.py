"""Domain enums. Stored as VARCHAR + CHECK constraint (not native PG enums) so adding a value
only needs a small migration."""

from enum import StrEnum

from sqlalchemy import Enum as SAEnum


def enum_type(enum_cls: type[StrEnum]) -> SAEnum:
    return SAEnum(
        enum_cls,
        name=enum_cls.__name__.lower(),
        native_enum=False,
        length=32,
        create_constraint=True,
        validate_strings=True,
        values_callable=lambda e: [m.value for m in e],
    )


class ListingType(StrEnum):
    SALE = "sale"
    RENT = "rent"


class PropertyType(StrEnum):
    APARTMENT = "apartment"
    VILLA = "villa"
    LAND = "land"
    OFFICE = "office"
    SHOP = "shop"
    OLD_BUILDING = "old_building"
    OTHER = "other"


class PropertyStatus(StrEnum):
    DRAFT = "draft"
    AVAILABLE = "available"
    RESERVED = "reserved"
    SOLD = "sold"
    RENTED = "rented"
    WITHDRAWN = "withdrawn"


class MediaKind(StrEnum):
    IMAGE = "image"
    VIDEO = "video"
    DOCUMENT = "document"
    FLOOR_PLAN = "floor_plan"


class ClientType(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"
    TENANT = "tenant"
    LANDLORD = "landlord"


class LeadSource(StrEnum):
    TELEGRAM = "telegram"
    INSTAGRAM = "instagram"
    DIVAR = "divar"
    SHEYPOOR = "sheypoor"
    WEBSITE = "website"
    PHONE = "phone"
    REFERRAL = "referral"
    WALK_IN = "walk_in"
    OTHER = "other"


class LeadStage(StrEnum):
    NEW = "new"
    CONTACTED = "contacted"
    QUALIFIED = "qualified"
    VIEWING_SCHEDULED = "viewing_scheduled"
    NEGOTIATION = "negotiation"
    WON = "won"
    LOST = "lost"


class ActivityType(StrEnum):
    NOTE = "note"
    CALL = "call"
    MESSAGE = "message"
    MEETING = "meeting"
    VIEWING = "viewing"
    EMAIL = "email"
    STATUS_CHANGE = "status_change"
    AI_SUMMARY = "ai_summary"
    SYSTEM = "system"


class ViewingStatus(StrEnum):
    SCHEDULED = "scheduled"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    NO_SHOW = "no_show"


class OfferStatus(StrEnum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    COUNTERED = "countered"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"
    EXPIRED = "expired"


class DealStage(StrEnum):
    NEGOTIATION = "negotiation"
    AGREED = "agreed"
    CONTRACT_PREPARATION = "contract_preparation"
    CONTRACT_SIGNED = "contract_signed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ParticipantRole(StrEnum):
    BUYER = "buyer"
    SELLER = "seller"
    TENANT = "tenant"
    LANDLORD = "landlord"
    AGENT = "agent"
    LAWYER = "lawyer"
    WITNESS = "witness"


class TaskStatus(StrEnum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class ReminderChannel(StrEnum):
    IN_APP = "in_app"
    TELEGRAM = "telegram"


class ReminderStatus(StrEnum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ConversationChannel(StrEnum):
    TELEGRAM = "telegram"


class ConversationStatus(StrEnum):
    OPEN = "open"
    AI_HANDLING = "ai_handling"
    ESCALATED = "escalated"
    CLOSED = "closed"


class MessageDirection(StrEnum):
    INBOUND = "inbound"
    OUTBOUND = "outbound"


class SenderType(StrEnum):
    CLIENT = "client"
    AI = "ai"
    EMPLOYEE = "employee"
    SYSTEM = "system"


class ContentType(StrEnum):
    TEXT = "text"
    PHOTO = "photo"
    DOCUMENT = "document"
    CONTACT = "contact"
    LOCATION = "location"
    OTHER = "other"


class NotificationType(StrEnum):
    TASK_DUE = "task_due"
    NEW_LEAD = "new_lead"
    ESCALATION = "escalation"
    PENDING_QUESTION = "pending_question"
    VIEWING_REMINDER = "viewing_reminder"
    SYSTEM = "system"


class AgentName(StrEnum):
    LEAD_QUALIFICATION = "lead_qualification"
    PROPERTY_MATCHING = "property_matching"
    CUSTOMER_SUPPORT = "customer_support"
    FOLLOW_UP = "follow_up"
    MANAGER_ASSISTANT = "manager_assistant"


class AgentRunStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    AWAITING_HUMAN = "awaiting_human"


class PendingQuestionStatus(StrEnum):
    OPEN = "open"
    ANSWERED = "answered"
    DISMISSED = "dismissed"


class DocumentSourceType(StrEnum):
    FAQ = "faq"
    POLICY = "policy"
    PROPERTY_DESCRIPTION = "property_description"
    GUIDE = "guide"
    OTHER = "other"


class Visibility(StrEnum):
    INTERNAL = "internal"  # staff only
    PUBLIC = "public"  # may be used in answers to customers


class IndexStatus(StrEnum):
    PENDING = "pending"
    INDEXED = "indexed"
    FAILED = "failed"
