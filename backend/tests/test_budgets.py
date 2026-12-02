import calendar
from datetime import date


def _auth_headers(client, email: str = "budgeta@example.com") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Budget User", "email": email, "password": "Password123"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


def _month_bounds(reference: date | None = None) -> tuple[date, date]:
    ref = reference or date.today()
    start = ref.replace(day=1)
    end = ref.replace(day=calendar.monthrange(ref.year, ref.month)[1])
    return start, end


def _previous_month_bounds() -> tuple[date, date]:
    today = date.today()
    if today.month == 1:
        previous = today.replace(year=today.year - 1, month=12, day=1)
    else:
        previous = today.replace(month=today.month - 1, day=1)
    return _month_bounds(previous)


def test_budgets_crud_and_limit_mapping(client):
    headers = _auth_headers(client)
    month_start, month_end = _month_bounds()

    created = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Kebutuhan Primer",
            "limit": 800000,
            "periodStart": month_start.isoformat(),
            "periodEnd": month_end.isoformat(),
        },
    )
    assert created.status_code == 201
    body = created.json()
    assert body["limit"] == 800000
    assert body["category"] == "Kebutuhan Primer"
    assert body["periodStart"] == month_start.isoformat()
    assert body["periodEnd"] == month_end.isoformat()

    listed = client.get("/api/v1/budgets", headers=headers)
    assert listed.status_code == 200
    assert len(listed.json()) == 1
    assert listed.json()[0]["limit"] == 800000

    updated = client.patch(
        f"/api/v1/budgets/{body['id']}",
        headers=headers,
        json={"limit": 950000},
    )
    assert updated.status_code == 200
    assert updated.json()["limit"] == 950000

    deleted = client.delete(f"/api/v1/budgets/{body['id']}", headers=headers)
    assert deleted.status_code == 204
    assert client.get("/api/v1/budgets", headers=headers).json() == []


def test_budgets_reject_duplicate_and_overlapping_period(client):
    headers = _auth_headers(client)
    month_start, month_end = _month_bounds()

    first = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Gaya Hidup",
            "limit": 300000,
            "periodStart": month_start.isoformat(),
            "periodEnd": month_end.isoformat(),
        },
    )
    assert first.status_code == 201

    overlap = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Gaya Hidup",
            "limit": 200000,
            "periodStart": month_start.isoformat(),
            "periodEnd": month_end.isoformat(),
        },
    )
    assert overlap.status_code == 409

    invalid_category = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Uang Saku",
            "limit": 200000,
            "periodStart": month_start.isoformat(),
            "periodEnd": month_end.isoformat(),
        },
    )
    assert invalid_category.status_code == 422

    invalid_dates = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Transportasi",
            "limit": 200000,
            "periodStart": month_end.isoformat(),
            "periodEnd": month_start.isoformat(),
        },
    )
    assert invalid_dates.status_code == 422


def test_budgets_roll_over_to_current_month_once(client):
    headers = _auth_headers(client, email="rollover@example.com")
    previous_start, previous_end = _previous_month_bounds()
    current_start, current_end = _month_bounds()

    created = client.post(
        "/api/v1/budgets",
        headers=headers,
        json={
            "category": "Transportasi",
            "limit": 250000,
            "periodStart": previous_start.isoformat(),
            "periodEnd": previous_end.isoformat(),
        },
    )
    assert created.status_code == 201

    listed = client.get("/api/v1/budgets", headers=headers)
    assert listed.status_code == 200
    current_budgets = [
        item for item in listed.json() if item["periodStart"] == current_start.isoformat()
    ]
    assert len(current_budgets) == 1
    assert current_budgets[0]["category"] == "Transportasi"
    assert current_budgets[0]["limit"] == 250000
    assert current_budgets[0]["periodEnd"] == current_end.isoformat()

    deleted = client.delete(
        f"/api/v1/budgets/{current_budgets[0]['id']}",
        headers=headers,
    )
    assert deleted.status_code == 204

    listed_again = client.get("/api/v1/budgets", headers=headers)
    assert listed_again.status_code == 200
    assert (
        len(
            [
                item
                for item in listed_again.json()
                if item["periodStart"] == current_start.isoformat()
            ]
        )
        == 0
    )


def test_budgets_multi_user_isolation(client):
    headers_a = _auth_headers(client, email="ba@example.com")
    headers_b = _auth_headers(client, email="bb@example.com")
    month_start, month_end = _month_bounds()

    created = client.post(
        "/api/v1/budgets",
        headers=headers_a,
        json={
            "category": "Pendidikan",
            "limit": 400000,
            "periodStart": month_start.isoformat(),
            "periodEnd": month_end.isoformat(),
        },
    )
    assert created.status_code == 201
    budget_id = created.json()["id"]

    assert client.get("/api/v1/budgets", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/api/v1/budgets/{budget_id}",
            headers=headers_b,
            json={"limit": 100000},
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/budgets/{budget_id}", headers=headers_b).status_code == 404


def test_active_budgets_consistency_across_reports_and_rule_engine(client):
    headers = _auth_headers(client, email="consistency@example.com")
    previous_start, previous_end = _previous_month_bounds()
    current_start, current_end = _month_bounds()

    # Create expired previous-month budget and an exceeding expense in previous month
    assert (
        client.post(
            "/api/v1/budgets",
            headers=headers,
            json={
                "category": "Gaya Hidup",
                "limit": 100000,
                "periodStart": previous_start.isoformat(),
                "periodEnd": previous_end.isoformat(),
            },
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/v1/transactions",
            headers=headers,
            json={
                "description": "Belanja bulan lalu",
                "amount": 312000,
                "type": "expense",
                "category": "Gaya Hidup",
                "date": previous_end.isoformat(),
            },
        ).status_code
        == 201
    )

    # Trigger rollover into current month & check active budgets have 0 spent in current month
    all_budgets = client.get("/api/v1/budgets", headers=headers).json()
    active_budgets = [
        b for b in all_budgets if b["periodStart"] <= date.today().isoformat() <= b["periodEnd"]
    ]
    assert len(active_budgets) == 1
    assert active_budgets[0]["periodStart"] == current_start.isoformat()
    assert active_budgets[0]["periodEnd"] == current_end.isoformat()

    # Analytics report & Rule Engine must only reflect active current-month budget (0 spent)
    report = client.get(
        "/api/v1/analytics/report", headers=headers, params={"preset": "30d"}
    ).json()
    assert len(report["budgets"]) == 1
    assert report["budgets"][0]["budget"]["category"] == "Gaya Hidup"
    assert report["budgets"][0]["used"] == 0
    assert not any("Gaya Hidup" in alert["title"] for alert in report["ruleAlerts"])

    eval_res = client.post("/api/v1/rule-engine/evaluate", headers=headers).json()
    assert not any("Gaya Hidup" in alert["title"] for alert in eval_res["alerts"])
