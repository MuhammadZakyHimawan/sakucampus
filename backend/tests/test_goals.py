def _auth_headers(client, email: str = "goala@example.com") -> dict[str, str]:
    response = client.post(
        "/api/v1/auth/register",
        json={"name": "Goal User", "email": email, "password": "Password123"},
    )
    assert response.status_code == 201
    return {"Authorization": f"Bearer {response.json()['accessToken']}"}


def test_goals_crud_and_contributions_aggregation(client):
    headers = _auth_headers(client)

    created = client.post(
        "/api/v1/goals",
        headers=headers,
        json={
            "name": "Dana Darurat",
            "targetAmount": 1500000,
            "deadline": "2027-06-01",
        },
    )
    assert created.status_code == 201
    goal = created.json()
    assert goal["savedAmount"] == 0

    contrib1 = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 250000, "note": "Sisihan pertama"},
    )
    assert contrib1.status_code == 201
    assert contrib1.json()["savedAmount"] == 250000

    contrib2 = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 350000},
    )
    assert contrib2.status_code == 201
    assert contrib2.json()["savedAmount"] == 600000

    listed = client.get("/api/v1/goals", headers=headers)
    assert listed.status_code == 200
    assert listed.json()[0]["savedAmount"] == 600000

    history = client.get(f"/api/v1/goals/{goal['id']}/contributions", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) == 2

    invalid_contrib = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 0},
    )
    assert invalid_contrib.status_code == 422

    updated = client.patch(
        f"/api/v1/goals/{goal['id']}",
        headers=headers,
        json={"name": "Dana Darurat Kuliah", "targetAmount": 2000000},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Dana Darurat Kuliah"
    assert updated.json()["savedAmount"] == 600000

    deleted = client.delete(f"/api/v1/goals/{goal['id']}", headers=headers)
    assert deleted.status_code == 204
    assert client.get("/api/v1/goals", headers=headers).json() == []


def test_goal_disbursement_rules_and_transaction_delete_sync(client):
    headers = _auth_headers(client, email="goalw@example.com")

    created = client.post(
        "/api/v1/goals",
        headers=headers,
        json={"name": "Ban Motor Baru", "targetAmount": 200000, "deadline": "2027-06-01"},
    )
    assert created.status_code == 201
    goal = created.json()
    assert goal["isDisbursed"] is False
    assert goal["withdrawnAmount"] == 0

    # Contribute partially (40%)
    contrib1 = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 80000},
    )
    assert contrib1.status_code == 201
    assert contrib1.json()["savedAmount"] == 80000
    assert contrib1.json()["isDisbursed"] is False

    # Partial withdrawal and disbursement before 100% must be rejected
    partial_withdraw = client.post(
        f"/api/v1/goals/{goal['id']}/withdrawals",
        headers=headers,
        json={"amount": 50000},
    )
    assert partial_withdraw.status_code == 422

    early_disburse = client.post(
        f"/api/v1/goals/{goal['id']}/disburse",
        headers=headers,
    )
    assert early_disburse.status_code == 422

    # Exceeding target contribution must be rejected
    exceeding_contribution = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 130000},
    )
    assert exceeding_contribution.status_code == 422

    # Complete target to 100%
    contrib2 = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 120000},
    )
    assert contrib2.status_code == 201
    assert contrib2.json()["savedAmount"] == 200000
    assert contrib2.json()["isDisbursed"] is False

    # Further contribution after 100% rejected
    after_target = client.post(
        f"/api/v1/goals/{goal['id']}/contributions",
        headers=headers,
        json={"amount": 1000},
    )
    assert after_target.status_code == 422

    # Full disbursement at 100% succeeds and keeps savedAmount == targetAmount (100%)
    disbursed = client.post(
        f"/api/v1/goals/{goal['id']}/disburse",
        headers=headers,
    )
    assert disbursed.status_code == 201
    disbursed_body = disbursed.json()
    assert disbursed_body["savedAmount"] == 200000
    assert disbursed_body["withdrawnAmount"] == 200000
    assert disbursed_body["isDisbursed"] is True

    # Duplicate disbursement rejected
    duplicate_disburse = client.post(
        f"/api/v1/goals/{goal['id']}/disburse",
        headers=headers,
    )
    assert duplicate_disburse.status_code == 422

    # Changing targetAmount after disbursement returns 422 (not 500)
    edit_target = client.patch(
        f"/api/v1/goals/{goal['id']}",
        headers=headers,
        json={"targetAmount": 250000},
    )
    assert edit_target.status_code == 422

    # Updating name after disbursement is still allowed
    rename = client.patch(
        f"/api/v1/goals/{goal['id']}",
        headers=headers,
        json={"name": "Ban Motor Baru (Cair)"},
    )
    assert rename.status_code == 200
    assert rename.json()["name"] == "Ban Motor Baru (Cair)"

    # Transaction delete synchronization:
    # 1. Deleting a savings transaction while goal is disbursed must return 422
    txs = client.get("/api/v1/transactions", headers=headers).json()
    savings_txs = [tx for tx in txs if tx["type"] == "savings"]
    withdrawal_txs = [tx for tx in txs if tx["type"] == "savings_withdrawal"]
    assert len(savings_txs) == 2
    assert len(withdrawal_txs) == 1

    del_savings_blocked = client.delete(
        f"/api/v1/transactions/{savings_txs[0]['id']}",
        headers=headers,
    )
    assert del_savings_blocked.status_code == 422

    # 2. Deleting savings_withdrawal reverts isDisbursed cleanly while keeping 100% saved
    del_withdrawal = client.delete(
        f"/api/v1/transactions/{withdrawal_txs[0]['id']}",
        headers=headers,
    )
    assert del_withdrawal.status_code == 204
    reverted_goal = client.get("/api/v1/goals", headers=headers).json()[0]
    assert reverted_goal["isDisbursed"] is False
    assert reverted_goal["withdrawnAmount"] == 0
    assert reverted_goal["savedAmount"] == 200000

    # 3. Now deleting a savings transaction succeeds and reduces savedAmount
    del_savings_ok = client.delete(
        f"/api/v1/transactions/{savings_txs[0]['id']}",
        headers=headers,
    )
    assert del_savings_ok.status_code == 204
    after_del = client.get("/api/v1/goals", headers=headers).json()[0]
    assert after_del["savedAmount"] == 200000 - savings_txs[0]["amount"]


def test_goals_multi_user_isolation(client):
    headers_a = _auth_headers(client, email="ga@example.com")
    headers_b = _auth_headers(client, email="gb@example.com")

    created = client.post(
        "/api/v1/goals",
        headers=headers_a,
        json={"name": "Laptop Baru", "targetAmount": 8000000, "deadline": "2027-08-01"},
    )
    goal_id = created.json()["id"]

    assert client.get("/api/v1/goals", headers=headers_b).json() == []
    assert (
        client.patch(
            f"/api/v1/goals/{goal_id}",
            headers=headers_b,
            json={"name": "Bajak"},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/goals/{goal_id}/contributions",
            headers=headers_b,
            json={"amount": 100000},
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/v1/goals/{goal_id}/disburse",
            headers=headers_b,
        ).status_code
        == 404
    )
    assert client.delete(f"/api/v1/goals/{goal_id}", headers=headers_b).status_code == 404
