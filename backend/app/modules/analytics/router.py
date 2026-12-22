"""Basic operational aggregates. Decision intelligence (trends, forecasting) is not implemented."""

from fastapi import APIRouter, Depends
from sqlalchemy import func, select

from app.api.deps import SessionDep, require_permission
from app.core.enums import DealStage, LeadStage
from app.modules.deals.models import Deal
from app.modules.leads.models import Lead
from app.modules.users.models import User

router = APIRouter()
# Agency-wide figures: require read_all so ordinary agents cannot see colleagues' performance.
Reader = Depends(require_permission("analytics:read_all"))


@router.get("/lead-funnel")
async def lead_funnel(session: SessionDep, _: User = Reader) -> dict[str, int]:
    rows = await session.execute(select(Lead.stage, func.count()).group_by(Lead.stage))
    counts = {stage.value: 0 for stage in LeadStage}
    counts.update({stage.value: n for stage, n in rows})
    return counts


@router.get("/agent-performance")
async def agent_performance(session: SessionDep, _: User = Reader) -> list[dict]:
    leads = (
        select(Lead.assigned_agent_id.label("uid"), func.count().label("leads"),
               func.count().filter(Lead.stage == LeadStage.WON).label("won"))
        .group_by(Lead.assigned_agent_id).subquery()
    )
    deals = (
        select(Deal.agent_id.label("uid"), func.count().label("completed"))
        .where(Deal.stage == DealStage.COMPLETED).group_by(Deal.agent_id).subquery()
    )
    rows = await session.execute(
        select(User.id, User.full_name, func.coalesce(leads.c.leads, 0), func.coalesce(leads.c.won, 0),
               func.coalesce(deals.c.completed, 0))
        .outerjoin(leads, leads.c.uid == User.id).outerjoin(deals, deals.c.uid == User.id)
        .where(User.is_active).order_by(User.full_name)
    )
    return [
        {"user_id": str(i), "full_name": n, "leads": total, "won_leads": w, "completed_deals": d,
         "conversion_rate": round(w / total, 3) if total else None}
        for i, n, total, w, d in rows
    ]
