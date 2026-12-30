"""Imports every model so Base.metadata is complete (used by Alembic and tests)."""

from app.db.base import Base
from app.modules.activities import models as _activities  # noqa: F401
from app.modules.ai import models as _ai  # noqa: F401
from app.modules.assistant import models as _assistant  # noqa: F401
from app.modules.audit import models as _audit  # noqa: F401
from app.modules.clients import models as _clients  # noqa: F401
from app.modules.conversations import models as _conversations  # noqa: F401
from app.modules.deals import models as _deals  # noqa: F401
from app.modules.knowledge_base import models as _knowledge  # noqa: F401
from app.modules.leads import models as _leads  # noqa: F401
from app.modules.messages import models as _messages  # noqa: F401
from app.modules.notifications import models as _notifications  # noqa: F401
from app.modules.offers import models as _offers  # noqa: F401
from app.modules.properties import models as _properties  # noqa: F401
from app.modules.tasks import models as _tasks  # noqa: F401
from app.modules.users import models as _users  # noqa: F401
from app.modules.viewings import models as _viewings  # noqa: F401

__all__ = ["Base"]
