"""Fictional demonstration dataset and a safe, idempotent seeding function.

Every name, organisation, amount and link below is invented. Source links point
to example.com. Deadlines are offsets from a reference date (default: today in
Europe/Riga) so the demo always has upcoming, today, past, rolling and unknown
deadlines; tests pass a fixed reference date for deterministic results.

Safety rule: seeding only happens into an EMPTY database. If any programme or
opportunity exists, nothing is written, so human edits are never overwritten.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    ConsortiumRequirement as CR,
    DeadlineType as DT,
    FundingBasis as FB,
    Opportunity,
    OpportunityStatus as S,
    Programme,
)

FICTIONAL_NOTE = "Fictional demonstration data, not a real funding call or programme."
DEMO_URL_BASE = "https://example.com/grantfinder-demo"


@dataclass(frozen=True)
class DemoProgramme:
    key: str
    name: str
    organisation: str
    description: str


@dataclass(frozen=True)
class DemoOpportunity:
    programme: str
    slug: str
    title: str
    summary: str
    deadline_offset: int | None  # days from reference date; None for rolling/unknown
    deadline_type: DT
    funding_max_eur: int | None
    funding_basis: FB
    funding_rate_pct: int | None
    trl_min: int | None
    trl_max: int | None
    consortium: CR
    status: S
    relevance: int | None
    next_action: str | None
    verified_offset: int | None  # days from reference date (<= 0); None = never verified


PROGRAMMES: list[DemoProgramme] = [
    DemoProgramme("aurora", "Aurora Deep-Tech Accelerator", "Aurora Innovation Agency",
                  "Grants for early and mid-stage deep-tech companies developing industrial AI and sensing."),
    DemoProgramme("meridian", "Meridian Industrial Automation Grants", "Meridian Manufacturing Council",
                  "Support for automation, robotics and quality inspection in manufacturing firms."),
    DemoProgramme("coastline", "Coastline Green Manufacturing Programme", "Coastline Regional Development Office",
                  "Funding for resource-efficient and low-waste production processes."),
    DemoProgramme("keystone", "Keystone SME Digitalisation Scheme", "Keystone Enterprise Bank",
                  "Vouchers and small grants that help SMEs adopt digital and AI tools."),
    DemoProgramme("lumen", "Lumen Collaborative Research Calls", "Lumen Research Consortium Office",
                  "Collaborative research calls linking universities, institutes and industry."),
]

OPPORTUNITIES: list[DemoOpportunity] = [
    # --- Aurora
    DemoOpportunity("aurora", "machine-vision-pilot-lines", "Machine Vision Pilot Lines 2027",
                    "Pilot deployment of machine-vision inspection on real production lines.",
                    9, DT.FIXED, 400_000, FB.PER_APPLICANT, 70, 5, 7, CR.SOLO_ALLOWED,
                    S.SELECTED, 9, "Draft technical annex and work plan", -2),
    DemoOpportunity("aurora", "seed-grant-industrial-ai", "Deep-Tech Seed Grant: Industrial AI",
                    "Seed funding for feasibility work on AI methods for industrial data.",
                    23, DT.FIXED, 150_000, FB.PER_APPLICANT, 80, 3, 5, CR.SOLO_ALLOWED,
                    S.EVALUATING, 7, "Check eligibility of company age", -5),
    DemoOpportunity("aurora", "scale-up-demonstrator", "Scale-up Demonstrator Call",
                    "Large demonstrators of near-market industrial technology by consortia.",
                    75, DT.FIXED, 2_500_000, FB.CONSORTIUM, 60, 6, 8, CR.CONSORTIUM_REQUIRED,
                    S.DISCOVERED, 6, "Identify possible consortium partners", -12),
    DemoOpportunity("aurora", "spring-call-previous", "Aurora Spring Call (previous round)",
                    "Previous round of the general deep-tech call, kept for history.",
                    -40, DT.FIXED, 300_000, FB.PER_APPLICANT, 70, 4, 6, CR.SOLO_ALLOWED,
                    S.SUBMITTED, 8, "Wait for evaluation result", -40),
    # --- Meridian
    DemoOpportunity("meridian", "quality-inspection-retrofit", "Automated Quality Inspection Retrofit",
                    "Retrofitting existing lines with automated optical quality inspection.",
                    16, DT.FIXED, 200_000, FB.PER_APPLICANT, 50, 6, 8, CR.SOLO_ALLOWED,
                    S.PREPARING, 10, "Collect pilot customer letter of support", -1),
    DemoOpportunity("meridian", "robotics-integration-vouchers", "Robotics Integration Vouchers",
                    "Small vouchers for integrating commercially available robots.",
                    None, DT.ROLLING, 50_000, FB.PER_APPLICANT, 50, 7, 9, CR.SOLO_ALLOWED,
                    S.EVALUATING, 6, None, -20),
    DemoOpportunity("meridian", "smart-factory-testbed-access", "Smart Factory Testbed Access",
                    "Announced access to a shared smart-factory testbed; conditions not yet published.",
                    None, DT.UNKNOWN, None, FB.UNKNOWN, None, None, None, CR.UNKNOWN,
                    S.DISCOVERED, None, "Check again when call text is published", None),
    DemoOpportunity("meridian", "industrial-sensor-networks", "Industrial Sensor Networks (previous round)",
                    "Consortium call on wireless sensor networks for factories.",
                    -95, DT.FIXED, 750_000, FB.CONSORTIUM, 65, 5, 7, CR.CONSORTIUM_REQUIRED,
                    S.REJECTED, 7, None, -95),
    # --- Coastline
    DemoOpportunity("coastline", "low-waste-production", "Low-Waste Production Processes",
                    "Process innovation that measurably reduces production waste.",
                    30, DT.FIXED, 600_000, FB.CONSORTIUM, 70, 5, 7, CR.CONSORTIUM_REQUIRED,
                    S.EVALUATING, 6, "Ask partner about waste baseline data", -3),
    DemoOpportunity("coastline", "energy-efficiency-smes", "Energy Efficiency in Manufacturing SMEs",
                    "Grants for SMEs implementing measured energy-efficiency improvements.",
                    44, DT.FIXED, 120_000, FB.PER_APPLICANT, 45, 6, 9, CR.SOLO_ALLOWED,
                    S.DISCOVERED, 5, None, -7),
    DemoOpportunity("coastline", "circular-materials", "Circular Materials Innovation",
                    "Open call on circular materials; maximum grant size not stated.",
                    None, DT.ROLLING, None, FB.UNKNOWN, 60, 4, None, CR.UNKNOWN,
                    S.DISCOVERED, 4, None, -30),
    # --- Keystone
    DemoOpportunity("keystone", "digital-transformation-vouchers", "Digital Transformation Vouchers",
                    "Vouchers for buying digitalisation consultancy services.",
                    None, DT.ROLLING, 25_000, FB.PER_APPLICANT, 75, None, None, CR.SOLO_ALLOWED,
                    S.NOT_PURSUING, 3, None, -60),
    DemoOpportunity("keystone", "ai-adoption-manufacturers", "AI Adoption Grant for Manufacturers",
                    "Grants for manufacturers adopting AI-based process or quality control.",
                    0, DT.FIXED, 100_000, FB.PER_APPLICANT, 60, 6, 8, CR.SOLO_ALLOWED,
                    S.SUBMITTED, 8, "Confirm submission receipt", 0),
    DemoOpportunity("keystone", "cybersecurity-industrial-smes", "Cybersecurity for Industrial SMEs",
                    "Support for securing operational technology in small manufacturers.",
                    120, DT.FIXED, 80_000, FB.PER_APPLICANT, 50, 7, 9, CR.SOLO_ALLOWED,
                    S.DISCOVERED, 4, None, None),
    DemoOpportunity("keystone", "export-readiness", "Keystone Export Readiness Call",
                    "Support for first export activities of SMEs.",
                    -10, DT.FIXED, 60_000, FB.PER_APPLICANT, 50, None, None, CR.SOLO_ALLOWED,
                    S.NOT_PURSUING, 2, None, -45),
    # --- Lumen
    DemoOpportunity("lumen", "optical-defect-detection-research", "Collaborative Research: Optical Defect Detection",
                    "Joint research on optical methods for detecting surface defects.",
                    58, DT.FIXED, 1_800_000, FB.CONSORTIUM, 100, 2, 4, CR.CONSORTIUM_REQUIRED,
                    S.EVALUATING, 8, "Contact university research group", -4),
    DemoOpportunity("lumen", "researcher-mobility-industry", "Researcher Mobility for Industry Partnerships",
                    "Funding for researchers to spend time in industrial companies.",
                    31, DT.FIXED, 90_000, FB.PER_APPLICANT, 100, None, None, CR.SOLO_ALLOWED,
                    S.DISCOVERED, 5, None, -8),
    DemoOpportunity("lumen", "joint-call-previous", "Lumen Joint Call (previous round)",
                    "Earlier collaborative research round; project was funded.",
                    -200, DT.FIXED, 2_000_000, FB.CONSORTIUM, 80, 3, 6, CR.CONSORTIUM_REQUIRED,
                    S.ACCEPTED, 9, "Report on project progress", -150),
]


@dataclass(frozen=True)
class SeedResult:
    seeded: bool
    programmes_created: int
    opportunities_created: int
    message: str


def _offset(reference: date, days: int | None) -> date | None:
    return None if days is None else reference + timedelta(days=days)


def seed_demo_data(session: Session, reference_date: date) -> SeedResult:
    """Insert the fictional dataset into an empty database; otherwise do nothing."""
    existing_programmes = session.scalar(select(func.count()).select_from(Programme))
    existing_opportunities = session.scalar(select(func.count()).select_from(Opportunity))
    if existing_programmes or existing_opportunities:
        return SeedResult(
            seeded=False,
            programmes_created=0,
            opportunities_created=0,
            message=(
                f"Database already contains data ({existing_programmes} programmes, "
                f"{existing_opportunities} opportunities). Nothing was changed."
            ),
        )

    programmes: dict[str, Programme] = {}
    for p in PROGRAMMES:
        programmes[p.key] = Programme(
            name=p.name,
            organisation=p.organisation,
            website_url=f"{DEMO_URL_BASE}/{p.key}",
            description=f"{p.description} {FICTIONAL_NOTE}",
        )
    session.add_all(programmes.values())

    for o in OPPORTUNITIES:
        session.add(
            Opportunity(
                programme=programmes[o.programme],
                title=o.title,
                description=f"{o.summary} {FICTIONAL_NOTE}",
                source_url=f"{DEMO_URL_BASE}/{o.programme}/{o.slug}",
                deadline=_offset(reference_date, o.deadline_offset),
                deadline_type=o.deadline_type,
                funding_max_eur=o.funding_max_eur,
                funding_basis=o.funding_basis,
                funding_rate_pct=o.funding_rate_pct,
                trl_min=o.trl_min,
                trl_max=o.trl_max,
                consortium_requirement=o.consortium,
                status=o.status,
                relevance_score=o.relevance,
                next_action=o.next_action,
                last_verified_at=_offset(reference_date, o.verified_offset),
            )
        )
    session.commit()
    return SeedResult(
        seeded=True,
        programmes_created=len(PROGRAMMES),
        opportunities_created=len(OPPORTUNITIES),
        message=(
            f"Seeded {len(PROGRAMMES)} fictional programmes and {len(OPPORTUNITIES)} "
            f"fictional opportunities (reference date {reference_date.isoformat()})."
        ),
    )
