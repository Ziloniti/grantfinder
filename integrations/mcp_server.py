"""Thin, read-only MCP adapter over app.tools (official `mcp` Python SDK 2.x, MCPServer).

Served by the main FastAPI app at /mcp (Streamable HTTP, stateless, JSON responses),
so it shares the app's database session factory and service layer. The web app
works without it (GRANTFINDER_MCP_ENABLED=false). Every tool is annotated
readOnlyHint=True and only calls read functions.
"""

from collections.abc import Callable
from datetime import date
from typing import Annotated, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import ToolAnnotations
from pydantic import Field
from sqlalchemy.orm import Session, sessionmaker

from app import __version__, tools
from app.models import ConsortiumRequirement, FundingBasis, OpportunityStatus

READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)

INSTRUCTIONS = (
    "GrantFinder stores funding opportunities (grant calls) and their application pipeline status. "
    "Answer only from tool results. Cite the source_url of each opportunity you mention. "
    "Say explicitly when a value is unknown (null) or when nothing matched; never invent calls or conditions. "
    "A database match is not confirmed eligibility. The public demo data is fictional."
)

StatusName = Literal[tuple(s.value for s in OpportunityStatus)]  # type: ignore[valid-type]


def build_mcp_server(session_factory: sessionmaker[Session], get_today: Callable[[], date]) -> MCPServer:
    mcp = MCPServer(
        name="GrantFinder",
        title="GrantFinder funding opportunities (read-only)",
        instructions=INSTRUCTIONS,
        version=__version__,
        log_level="WARNING",
    )

    @mcp.tool(
        name="search_opportunities",
        title="Search funding opportunities",
        annotations=READ_ONLY,
        description=(
            "Use this to FIND stored funding calls that match criteria, e.g. 'calls for TRL 6 that allow a "
            "single applicant', 'calls with at least 500000 EUR', 'open calls from programme X', or a keyword. "
            "Returns matching rows (id, title, programme, deadline, days_remaining, funding and its basis, "
            "TRL range, consortium rule, status, relevance, source_url), total count and notes about records "
            "excluded because a needed value is unknown. If total is 0, tell the user nothing was found. "
            "For full details of one result, call get_opportunity_details with its id. "
            "For 'what closes in the next N days' use get_upcoming_deadlines instead."
        ),
    )
    def search_opportunities(
        query: Annotated[str | None, Field(description="Keyword(s) matched in title, description or programme name.")] = None,
        programme_id: Annotated[int | None, Field(description="Only calls of this programme (ids from list_programmes).")] = None,
        status: Annotated[list[StatusName] | None, Field(description="Internal pipeline statuses to include.")] = None,
        deadline_state: Annotated[
            Literal["open", "upcoming", "expired", "rolling", "unknown"] | None,
            Field(description="open = fixed deadline today or later, or rolling; upcoming = fixed, today or later; "
                              "expired = fixed deadline already passed."),
        ] = None,
        trl: Annotated[int | None, Field(ge=1, le=9, description="Technology readiness level the call's TRL range "
                                         "must include. Calls with unknown TRL never match (they are counted).")] = None,
        min_funding_eur: Annotated[int | None, Field(ge=0, description="Minimum maximum-funding amount in EUR. "
                                                     "Calls with unknown funding never match.")] = None,
        funding_basis: Annotated[FundingBasis | None, Field(description="per_applicant or consortium amounts.")] = None,
        consortium_requirement: Annotated[ConsortiumRequirement | None, Field(
            description="solo_allowed = a single applicant may apply; consortium_required.")] = None,
        min_relevance: Annotated[int | None, Field(ge=1, le=10, description="Minimum internal relevance score.")] = None,
        sort: Annotated[
            Literal["deadline", "-deadline", "relevance", "-relevance", "title", "funding", "-funding"],
            Field(description="Sort order; 'deadline' = soonest open deadline first. Prefix '-' = descending."),
        ] = "deadline",
        page_size: Annotated[int, Field(ge=1, le=50, description="Maximum rows to return.")] = 20,
    ) -> dict:
        with session_factory() as session:
            return tools.search_opportunities_tool(
                session, get_today(), q=query, programme_id=programme_id, status=status,
                deadline_state=deadline_state, trl=trl, min_funding_eur=min_funding_eur,
                funding_basis=funding_basis, consortium_requirement=consortium_requirement,
                min_relevance=min_relevance, sort=sort, page_size=page_size,
            )

    @mcp.tool(
        name="get_opportunity_details",
        title="Get one opportunity's details",
        annotations=READ_ONLY,
        description=(
            "Use this when the user asks about ONE specific opportunity (by id, or after a search) and needs its "
            "full record: description, programme and organisation, deadline and days remaining, maximum funding "
            "with its basis, funding rate, TRL range, consortium rule, status, relevance, next action, last "
            "verification date and source_url. Returns found=false with a message if the id does not exist."
        ),
    )
    def get_opportunity_details(
        opportunity_id: Annotated[int, Field(ge=1, description="The opportunity id (from search results).")],
    ) -> dict:
        with session_factory() as session:
            return tools.get_opportunity_details_tool(session, get_today(), opportunity_id)

    @mcp.tool(
        name="get_upcoming_deadlines",
        title="List upcoming fixed deadlines",
        annotations=READ_ONLY,
        description=(
            "Use this for questions like 'which calls close in the next 30 days?'. Returns calls with a FIXED "
            "deadline from today through today + days (inclusive), soonest first, with days_remaining and "
            "source_url. Rolling, unknown and already expired deadlines are excluded. If count is 0, say that "
            "no fixed deadlines fall in the window."
        ),
    )
    def get_upcoming_deadlines(
        days: Annotated[int, Field(ge=0, le=365, description="Window length in calendar days (Europe/Riga).")] = 30,
    ) -> dict:
        with session_factory() as session:
            return tools.get_upcoming_deadlines_tool(session, get_today(), days)

    @mcp.tool(
        name="list_programmes",
        title="List funding programmes",
        annotations=READ_ONLY,
        description=(
            "Use this to see which funding programmes exist (id, name, organisation, website, number of stored "
            "opportunities), e.g. before filtering search_opportunities by programme_id."
        ),
    )
    def list_programmes() -> dict:
        with session_factory() as session:
            return tools.list_programmes_tool(session, get_today())

    return mcp


def transport_security(allowed_hosts: str, allowed_origins: str) -> TransportSecuritySettings:
    split = lambda value: [item.strip() for item in value.split(",") if item.strip()]  # noqa: E731
    return TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=split(allowed_hosts),
        allowed_origins=split(allowed_origins),
    )
