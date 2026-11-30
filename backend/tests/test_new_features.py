from datetime import date, timedelta

from app.config import get_settings
from app.modules.nlp.service import parse_transactions_text


def _auth_headers(client, email: str, name: str) -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": "Password123"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


def test_nlp_splits_multiple_items_and_inherits_date():
    results = parse_transactions_text(
        "18 November 2025: beli ketoprak 22k, minuman 4k",
        reference_date=date(2025, 11, 20),
    )

    assert len(results) == 2
    assert [item.amount for item in results] == [22_000, 4_000]
    assert all(item.date == date(2025, 11, 18) for item in results)


def test_custom_expense_categories_are_user_scoped(client):
    headers = _auth_headers(client, "categories@example.com", "Kategori User")
    other_headers = _auth_headers(client, "other@example.com", "User Lain")

    created = client.post(
        "/api/v1/expense-categories",
        headers=headers,
        json={"name": "Kuliah"},
    )
    assert created.status_code == 201
    category_id = created.json()["id"]

    listed = client.get("/api/v1/expense-categories", headers=headers)
    assert listed.status_code == 200
    names = [item["name"] for item in listed.json()]
    assert "Kuliah" in names
    assert any(item["isDefault"] for item in listed.json())

    other_listed = client.get("/api/v1/expense-categories", headers=other_headers)
    assert "Kuliah" not in [item["name"] for item in other_listed.json()]

    created_transaction = client.post(
        "/api/v1/transactions",
        headers=headers,
        json={
            "description": "Bayar kursus",
            "amount": 150_000,
            "type": "expense",
            "category": "Kuliah",
            "date": date.today().isoformat(),
        },
    )
    assert created_transaction.status_code == 201

    blocked_delete = client.delete(f"/api/v1/expense-categories/{category_id}", headers=headers)
    assert blocked_delete.status_code == 409

    unused = client.post(
        "/api/v1/expense-categories",
        headers=headers,
        json={"name": "Hobi Baru"},
    )
    assert unused.status_code == 201
    deleted = client.delete(f"/api/v1/expense-categories/{unused.json()['id']}", headers=headers)
    assert deleted.status_code == 204


def test_goal_contribution_creates_savings_and_reduces_balance(client):
    headers = _auth_headers(client, "savings@example.com", "Penabung")
    client.patch(
        "/api/v1/settings/finance",
        headers=headers,
        json={"initialBalance": 1_000_000, "minBalance": 100_000},
    )
    goal = client.post(
        "/api/v1/goals",
        headers=headers,
        json={
            "name": "Dana Darurat",
            "targetAmount": 500_000,
            "deadline": (date.today() + timedelta(days=30)).isoformat(),
        },
    )
    assert goal.status_code == 201

    contribution = client.post(
        f"/api/v1/goals/{goal.json()['id']}/contributions",
        headers=headers,
        json={"amount": 200_000},
    )
    assert contribution.status_code == 201
    assert contribution.json()["savedAmount"] == 200_000

    transactions = client.get("/api/v1/transactions", headers=headers, params={"type": "savings"})
    assert transactions.status_code == 200
    assert len(transactions.json()) == 1
    assert transactions.json()[0]["category"] == "Tabungan"
    assert transactions.json()[0]["source"] == "manual"

    summary = client.get("/api/v1/analytics/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["summary"]["balance"] == 800_000


def test_education_articles_require_admin_for_cms(client):
    settings = get_settings()
    previous = settings.admin_emails
    settings.admin_emails = "admin@example.com"
    try:
        admin_headers = _auth_headers(client, "admin@example.com", "Admin")
        user_headers = _auth_headers(client, "reader@example.com", "Pembaca")

        public_before = client.get("/api/v1/education/articles", headers=user_headers)
        assert public_before.status_code == 200
        assert public_before.json() == []

        created = client.post(
            "/api/v1/education/admin/articles",
            headers=admin_headers,
            json={
                "title": "Mengatur Uang Saku",
                "linkUrl": "https://example.com/artikel",
                "tags": ["Manajemen"],
                "isPublished": True,
            },
        )
        assert created.status_code == 201
        assert created.json()["isPublished"] is True
        assert created.json()["publishedAt"]

        denied = client.post(
            "/api/v1/education/admin/articles",
            headers=user_headers,
            json={
                "title": "Artikel Tanpa Akses",
                "linkUrl": "https://example.com/tidak-ada",
                "tags": [],
                "isPublished": True,
            },
        )
        assert denied.status_code == 403

        public_after = client.get("/api/v1/education/articles", headers=user_headers)
        assert len(public_after.json()) == 1
        assert public_after.json()[0]["title"] == "Mengatur Uang Saku"

        admin_list = client.get("/api/v1/education/admin/articles", headers=admin_headers)
        assert admin_list.status_code == 200
        assert len(admin_list.json()) == 1
    finally:
        settings.admin_emails = previous
