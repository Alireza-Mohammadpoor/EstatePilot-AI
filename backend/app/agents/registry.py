from app.agents.common.graph import AgentSpec
from app.agents.customer_support.agent import SPEC as CUSTOMER_SUPPORT
from app.agents.follow_up.agent import SPEC as FOLLOW_UP
from app.agents.lead_qualification.agent import SPEC as LEAD_QUALIFICATION
from app.agents.manager_assistant.agent import SPEC as MANAGER_ASSISTANT
from app.agents.property_matching.agent import SPEC as PROPERTY_MATCHING
from app.core.enums import AgentName

AGENTS: dict[AgentName, AgentSpec] = {
    AgentName(s.name): s
    for s in (LEAD_QUALIFICATION, PROPERTY_MATCHING, CUSTOMER_SUPPORT, FOLLOW_UP, MANAGER_ASSISTANT)
}
