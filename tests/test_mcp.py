"""MCP adapter: tool discovery, read-only behaviour, not-found handling, HTTP transport,
and consistency of AI tool results with the website and REST API before and after a web edit."""

import asyncio
import json
import re
import secrets

import pytest
from mcp import Client
from sqlalchemy.orm import sessionmaker

from app.auth import hash_password
from integrations.mcp_server import build_mcp_server
from tests.conftest import REF_DATE

MCP_HEADERS = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
PROTOCOL = "2025-06-18"
ADMIN_PASSWORD = secrets.token_urlsafe(24)  # random per test run


def call(server, name: str, arguments: dict | None = None):
    async def run():
        async with Client(server) as client:
            return await client.call_tool(name, arguments or {})
    return asyncio.run(run())


def payload(result) -> dict:
    assert not result.is_error, result.content[0].text
    return json.loads(result.content[0].text)


@pytest.fixture
def server(seeded_session, migrated_engine):
    return build_mcp_server(sessionmaker(bind=migrated_engine), lambda: REF_DATE)


def test_tools_are_discoverable_and_read_only(server):
    async def run():
        async with Client(server) as client:
            return (await client.list_tools()).tools
    tools = {t.name: t for t in asyncio.run(run())}
    assert set(tools) == {"search_opportunities", "get_opportunity_details", "get_upcoming_deadlines",
                          "list_programmes"}
    for tool in tools.values():
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.description.startswith("Use this")  # each description says when to use it


def test_upcoming_deadlines_tool(server):
    data = payload(call(server, "get_upcoming_deadlines", {"days": 30}))
    assert data["count"] == 5
    assert [i["title"] for i in data["items"]][0] == "AI Adoption Grant for Manufacturers"
    assert all(i["source_url"].startswith("https://example.com/") for i in data["items"])
    assert "fictional" in data["data_notice"]


def test_zero_day_window_includes_today_and_empty_search(server):
    data = payload(call(server, "get_upcoming_deadlines", {"days": 0}))
    assert data["count"] == 1  # the call closing today
    assert payload(call(server, "search_opportunities", {"query": "space tourism"}))["total"] == 0


def test_search_tool_trl6_solo_reports_unknowns(server):
    data = payload(call(server, "search_opportunities", {"trl": 6, "consortium_requirement": "solo_allowed"}))
    assert data["total"] == 5
    assert data["excluded_unknown_trl"] == 3
    assert "unknown" in data["notes"][0]


def test_search_tool_no_match_message(server):
    data = payload(call(server, "search_opportunities", {"query": "quantum underwater basket weaving"}))
    assert data["total"] == 0 and data["items"] == []
    assert data["message"].startswith("No stored opportunities match")


def test_details_tool_found_and_not_found(server):
    first = payload(call(server, "search_opportunities", {"query": "Machine Vision"}))["items"][0]
    data = payload(call(server, "get_opportunity_details", {"opportunity_id": first["id"]}))
    assert data["found"] is True
    opp = data["opportunity"]
    assert opp["funding_max_eur"] == 400000 and opp["funding_basis_explained"] == "maximum per applicant"
    assert opp["deadline"] == "2026-12-30" and opp["days_remaining"] == 9

    missing = payload(call(server, "get_opportunity_details", {"opportunity_id": 99999}))
    assert missing["found"] is False and "No opportunity with ID 99999" in missing["message"]


def test_invalid_tool_arguments_return_tool_error(server):
    result = call(server, "search_opportunities", {"trl": 42})
    assert result.is_error
    result = call(server, "get_upcoming_deadlines", {"days": 9999})
    assert result.is_error


def test_list_programmes_tool(server):
    data = payload(call(server, "list_programmes"))
    assert data["count"] == 5


# ---------------------------------------------------------------- over HTTP, inside the real app


def mcp_post(client, body: dict, initialized: bool = True):
    headers = {**MCP_HEADERS, **({"mcp-protocol-version": PROTOCOL} if initialized else {})}
    return client.post("/mcp", json=body, headers=headers)


def tool_call_http(client, name: str, arguments: dict) -> dict:
    r = mcp_post(client, {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                          "params": {"name": name, "arguments": arguments}})
    assert r.status_code == 200, r.text
    return json.loads(r.json()["result"]["content"][0]["text"])


@pytest.fixture
def app_client(make_client):
    return make_client(mcp_allowed_hosts="testserver", admin_password_hash=hash_password(ADMIN_PASSWORD),
                       session_secret=secrets.token_urlsafe(48))


def test_mcp_http_initialize_list_and_call(app_client):
    init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
            "params": {"protocolVersion": PROTOCOL, "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}}
    r = mcp_post(app_client, init, initialized=False)
    assert r.status_code == 200 and r.json()["result"]["serverInfo"]["name"] == "GrantFinder"
    tools = mcp_post(app_client, {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}).json()["result"]["tools"]
    assert len(tools) == 4
    assert tool_call_http(app_client, "get_upcoming_deadlines", {"days": 30})["count"] == 5


def test_mcp_rejects_unknown_host(make_client):
    client = make_client()  # default allowed hosts: 127.0.0.1 / localhost only; TestClient sends 'testserver'
    r = mcp_post(client, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
    assert r.status_code in (403, 421)


def test_mcp_can_be_disabled(make_client):
    client = make_client(mcp_enabled=False)
    assert client.post("/mcp", json={}, headers=MCP_HEADERS).status_code == 404
    assert client.get("/").status_code == 200  # the web app works without the adapter


def test_site_api_and_tool_agree_before_and_after_web_edit(app_client):
    """Demo T2 row 4: change a deadline on the website, the AI tool result changes too."""
    def website_upcoming():
        html = app_client.get("/").text
        section = html.split("Upcoming deadlines", 1)[1].split("Application pipeline", 1)[0]
        return re.findall(r'href="/opportunities/\d+">([^<]+)</a>', section)

    def api_upcoming():
        return [i["title"] for i in app_client.get("/api/v1/deadlines", params={"days": 30}).json()["items"]]

    def tool_upcoming():
        return [i["title"] for i in tool_call_http(app_client, "get_upcoming_deadlines", {"days": 30})["items"]]

    before = tool_upcoming()
    assert before == api_upcoming() == website_upcoming()
    assert "Researcher Mobility for Industry Partnerships" not in before

    # Sign in and move the Researcher Mobility deadline (day +31) to day +12 through the real web form.
    token = lambda html: re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)  # noqa: E731
    app_client.post("/login", data={"username": "admin", "password": ADMIN_PASSWORD,
                                    "csrf_token": token(app_client.get("/login").text), "next": "/"})
    opp_id = app_client.get("/api/v1/opportunities", params={"q": "Researcher Mobility"}).json()["items"][0]["id"]
    detail = app_client.get(f"/api/v1/opportunities/{opp_id}").json()
    form_html = app_client.get(f"/opportunities/{opp_id}/edit").text
    form = {k: ("" if v is None else str(v)) for k, v in {
        "programme_id": detail["programme_id"], "title": detail["title"], "description": detail["description"],
        "source_url": detail["source_url"], "deadline_type": "fixed", "deadline": "2027-01-02",
        "funding_max_eur": detail["funding_max_eur"], "funding_basis": detail["funding_basis"],
        "funding_rate_pct": detail["funding_rate_pct"], "trl_min": detail["trl_min"], "trl_max": detail["trl_max"],
        "consortium_requirement": detail["consortium_requirement"], "status": detail["status"],
        "relevance_score": detail["relevance_score"], "next_action": detail["next_action"],
        "last_verified_at": detail["last_verified_at"],
    }.items()}
    r = app_client.post(f"/opportunities/{opp_id}/edit", data={**form, "csrf_token": token(form_html)},
                        follow_redirects=False)
    assert r.status_code == 303

    after = tool_upcoming()
    assert after == api_upcoming() == website_upcoming()
    assert "Researcher Mobility for Industry Partnerships" in after and len(after) == 6
