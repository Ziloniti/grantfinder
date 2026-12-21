"""Read-only REST API: success, validation, empty results and missing records."""

import pytest


@pytest.fixture
def client(make_client):
    return make_client()


def test_programmes(client):
    r = client.get("/api/v1/programmes")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == body["total"] == 5
    assert {"id", "name", "organisation", "website_url", "opportunity_count"} <= set(body["items"][0])


def test_opportunities_list_with_pagination_metadata(client):
    body = client.get("/api/v1/opportunities", params={"page_size": 5, "page": 2}).json()
    assert body["total"] == 18 and body["count"] == 5 and body["page"] == 2 and body["pages"] == 4
    assert body["reference_date"] == "2026-12-21"
    item = body["items"][0]
    for key in ("id", "title", "programme", "deadline", "deadline_state", "days_remaining", "funding_max_eur",
                "funding_basis", "trl_min", "trl_max", "status", "source_url"):
        assert key in item


def test_opportunities_filters_and_unknown_notes(client):
    body = client.get("/api/v1/opportunities",
                      params={"trl": 6, "consortium_requirement": "solo_allowed"}).json()
    assert body["total"] == 5
    assert body["excluded_unknown_trl"] == 3 and body["notes"]


def test_status_filter_accepts_multiple_values(client):
    body = client.get("/api/v1/opportunities", params=[("status", "submitted"), ("status", "accepted")]).json()
    assert body["total"] == 3


def test_empty_result_has_message(client):
    body = client.get("/api/v1/opportunities", params={"q": "space tourism"}).json()
    assert body["items"] == [] and body["total"] == 0
    assert body["message"] == "No stored opportunities match these filters."


@pytest.mark.parametrize("params", [
    {"page_size": 1000}, {"trl": 12}, {"sort": "id desc"}, {"status": "won"}, {"page": 0},
    {"unknown_param": "x"},
])
def test_invalid_parameters_rejected(client, params):
    assert client.get("/api/v1/opportunities", params=params).status_code == 422


def test_detail_and_missing(client):
    first = client.get("/api/v1/opportunities").json()["items"][0]
    body = client.get(f"/api/v1/opportunities/{first['id']}").json()
    assert body["title"] == first["title"]
    assert body["verification_status"] in ("verified", "not verified")
    assert body["is_fictional_demo_data"] is True
    r = client.get("/api/v1/opportunities/99999")
    assert r.status_code == 404 and r.json() == {"detail": "Opportunity not found"}


def test_deadlines_window(client):
    body = client.get("/api/v1/deadlines", params={"days": 30}).json()
    assert body["count"] == 5
    assert [i["days_remaining"] for i in body["items"]] == [0, 9, 16, 23, 30]
    assert client.get("/api/v1/deadlines", params={"days": 400}).status_code == 422
    assert client.get("/api/v1/deadlines", params={"days": -1}).status_code == 422


def test_summary(client):
    body = client.get("/api/v1/summary").json()
    assert body["total"] == 18 and body["upcoming_30"] == 5 and body["by_status"]["discovered"] == 6


def test_no_write_methods_on_api(client):
    assert client.post("/api/v1/opportunities", json={}).status_code == 405
    assert client.delete("/api/v1/opportunities/1").status_code == 405
    assert client.put("/api/v1/opportunities/1", json={}).status_code == 405
