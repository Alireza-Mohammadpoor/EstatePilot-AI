"""RBAC definitions. Permissions are strings `<resource>:<action>`.

Roles live in the database (`roles.permissions`), seeded from DEFAULT_ROLE_PERMISSIONS by
`python -m scripts.seed`. Superusers bypass permission checks.
"""

BUSINESS_RESOURCES = [
    "properties", "clients", "leads", "crm", "activities", "viewings", "offers", "deals",
    "tasks", "conversations", "notifications", "analytics", "knowledge", "ai",
]
ACTIONS = ["read", "write", "delete", "read_all"]  # read_all = see records of other agents

EXTRA_PERMISSIONS = [
    "users:read", "users:manage", "settings:manage", "audit:read", "pending_questions:answer",
]

ALL_PERMISSIONS: list[str] = sorted(
    [f"{r}:{a}" for r in BUSINESS_RESOURCES for a in ACTIONS] + EXTRA_PERMISSIONS
)

_AGENT_WRITE = [
    "properties", "clients", "leads", "crm", "activities", "viewings", "offers", "deals",
    "tasks", "conversations", "notifications", "ai",
]

DEFAULT_ROLE_PERMISSIONS: dict[str, list[str]] = {
    "admin": ALL_PERMISSIONS,
    "manager": [p for p in ALL_PERMISSIONS if p not in {"users:manage", "settings:manage"}],
    "agent": sorted(
        [f"{r}:read" for r in BUSINESS_RESOURCES if r != "knowledge"]
        + [f"{r}:write" for r in _AGENT_WRITE]
        + ["users:read"]
    ),
    "assistant": sorted(
        [f"{r}:read" for r in BUSINESS_RESOURCES if r not in {"analytics", "knowledge", "ai"}]
        + [f"{r}:write" for r in ("tasks", "activities", "viewings", "notifications")]
        + [f"{r}:read_all" for r in ("properties", "clients", "viewings", "tasks")]
    ),
}
ROLE_DESCRIPTIONS = {
    "admin": "Full access, including users and settings",
    "manager": "Full business access, all agents' records, pending-question approval",
    "agent": "Works on own clients, leads, viewings and deals",
    "assistant": "Office assistant: scheduling, tasks and read access",
}
