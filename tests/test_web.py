"""Public HTML views (read-only) against the seeded demo data."""

import re

import pytest


@pytest.fixture
def client(make_client):
    return make_client()


def test_dashboard_shows_computed_figures(client):
    r = client.get("/")
    assert r.status_code == 200
    html = r.text
    assert "Dashboard" in html and "fictional" in html
    # Upcoming deadlines (next 30 days) in chronological order.
    order = [html.index(t) for t in (
        "AI Adoption Grant for Manufacturers",
        "Machine Vision Pilot Lines 2027",
        "Automated Quality Inspection Retrofit",
        "Deep-Tech Seed Grant: Industrial AI",
        "Low-Waste Production Processes",
    )]
    assert order == sorted(order)
    assert "Researcher Mobility" not in html  # day +31: outside the window
    assert re.search(r'card-value">13<.*?Open calls', html, re.S)
    assert re.search(r'card-value">5<.*?Deadlines in 30 days', html, re.S)
    assert re.search(r'card-value">12<.*?Active in pipeline', html, re.S)


def test_dashboard_on_empty_database(make_client):
    r = make_client(seed=False).get("/")
    assert r.status_code == 200
    assert "No fixed deadlines in the next 30 days." in r.text


def test_list_shows_all_records_by_default(client):
    r = client.get("/opportunities")
    assert r.status_code == 200
    assert "18 opportunities" in r.text
    assert r.text.count('class="title-link"') == 18


def test_list_search_and_filters(client):
    r = client.get("/opportunities", params={"q": "vision"})
    assert "1 opportunity match the filters" in r.text
    assert "Machine Vision Pilot Lines 2027" in r.text

    r = client.get("/opportunities", params={"trl": "6", "consortium_requirement": "solo_allowed"})
    assert "5 opportunities match" in r.text
    assert "unknown or incomplete TRL range" in r.text  # unknowns are explained, not hidden


def test_list_empty_state_and_reset_link(client):
    r = client.get("/opportunities", params={"q": "space tourism"})
    assert "No opportunities match these filters." in r.text
    assert 'href="/opportunities">Reset filters' in r.text


def test_list_ignores_invalid_filter_with_message(client):
    r = client.get("/opportunities", params={"trl": "42", "sort": "nonsense"})
    assert r.status_code == 200
    assert "Some filters were ignored" in r.text
    assert "18 opportunities" in r.text


def test_list_preserves_filter_state(client):
    r = client.get("/opportunities", params={"q": "grant", "deadline_state": "open"})
    assert 'value="grant"' in r.text
    assert '<option value="open" selected>' in r.text


def test_list_pagination(client):
    # Default page size is 25, so all 18 demo rows fit on one page and no pager is shown.
    # Paging itself is covered in test_services.test_pagination.
    r = client.get("/opportunities")
    assert 'aria-label="Pages"' not in r.text
    r = client.get("/opportunities", params={"page": "2"})
    assert r.status_code == 200 and "18 opportunities" in r.text


def test_detail_page_shows_all_fields(client):
    list_html = client.get("/opportunities", params={"q": "Machine Vision"}).text
    opp_id = re.search(r'href="/opportunities/(\d+)"', list_html).group(1)
    r = client.get(f"/opportunities/{opp_id}")
    assert r.status_code == 200
    for text in ("Machine Vision Pilot Lines 2027", "Aurora Deep-Tech Accelerator", "in 9 days",
                 "maximum per applicant", "70% of eligible costs", "TRL 5–7",
                 "Single applicant allowed", "Selected", "9 / 10", "Draft technical annex",
                 "https://example.com/grantfinder-demo/aurora/machine-vision-pilot-lines",
                 'rel="noopener noreferrer"'):
        assert text in r.text, text


def test_detail_unknown_values_are_explicit(client):
    list_html = client.get("/opportunities", params={"q": "Smart Factory"}).text
    opp_id = re.search(r'href="/opportunities/(\d+)"', list_html).group(1)
    html = client.get(f"/opportunities/{opp_id}").text
    assert "Deadline unknown" in html
    assert "Not verified" in html and "Not scored" in html


def test_missing_opportunity_returns_friendly_404(client):
    r = client.get("/opportunities/99999")
    assert r.status_code == 404
    assert "Page not found." in r.text


def test_programmes_page(client):
    r = client.get("/programmes")
    assert r.status_code == 200
    assert r.text.count('data-label="Programme"') == 5


def test_static_css_served(client):
    r = client.get("/static/css/app.css")
    assert r.status_code == 200 and "--accent" in r.text


def test_templates_escape_user_text(make_client, migrated_engine):
    from sqlalchemy import select
    from sqlalchemy.orm import sessionmaker

    from app.models import Opportunity

    client = make_client()
    with sessionmaker(bind=migrated_engine)() as s:
        opp = s.scalars(select(Opportunity)).first()
        opp.title = "<script>alert(1)</script>"
        s.commit()
        opp_id = opp.id
    html = client.get(f"/opportunities/{opp_id}").text
    assert "<script>alert(1)</script>" not in html
    assert "&lt;script&gt;" in html
