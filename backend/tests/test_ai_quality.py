from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.ai_prediction import AiPrediction
from app.models.ai_suggestion import AiSuggestion
from app.models.customer import Customer
from app.models.membership import Membership
from app.models.ticket import Ticket


def _register_and_login(client, email: str, full_name: str) -> tuple[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": full_name},
    )
    assert reg.status_code == 201
    user_id = reg.json()["id"]
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    assert login.status_code == 200
    return user_id, login.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_ai_performance_empty_dataset(client):
    _, token = _register_and_login(client, "owner-aiq-empty@example.com", "Owner Empty")
    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "AIQ Empty", "slug": "aiq-empty", "business_type": "ecommerce"},
        headers=_headers(token),
    ).json()
    res = client.get(f"/api/v1/workspaces/{ws['id']}/analytics/ai/performance", headers=_headers(token))
    assert res.status_code == 200
    data = res.json()
    assert data["summary"]["total_suggestions"] == 0
    assert data["summary"]["review_rate"] is None
    assert data["summary"]["acceptance_rate"] is None
    assert data["prediction_review"]["manual_review_coverage"] is None
    assert data["review_time"]["avg_review_minutes"] is None


def test_ai_performance_metrics_no_fanout_review_time_and_rbac(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-aiq@example.com", "Owner AIQ")
    agent_id, agent_token = _register_and_login(client, "agent-aiq@example.com", "Agent AIQ")
    _, outsider_token = _register_and_login(client, "out-aiq@example.com", "Outsider AIQ")

    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "AIQ Store", "slug": "aiq-store", "business_type": "electronics"},
        headers=_headers(owner_token),
    ).json()
    ws_id = ws["id"]

    db_session.add(Membership(organization_id=UUID(ws_id), user_id=UUID(agent_id), role="AGENT"))
    cust = Customer(organization_id=UUID(ws_id), full_name="Khach AIQ", email="kaiq@example.com")
    db_session.add(cust)
    db_session.flush()

    now = datetime.now(timezone.utc)
    # T1 assigned to agent_id (SHIPPING, NEGATIVE)
    t1 = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        assigned_user_id=UUID(agent_id),
        subject="Giao hang cham",
        description="Desc",
        category="SHIPPING",
        sentiment="NEGATIVE",
        priority="HIGH",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
        created_at=now - timedelta(hours=5),
    )
    # T2 unassigned (category=None, sentiment=None)
    t2 = Ticket(
        organization_id=UUID(ws_id),
        customer_id=cust.id,
        assigned_user_id=None,
        subject="Hoi thong tin",
        description="Desc 2",
        category=None,
        sentiment=None,
        priority="LOW",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
        created_at=now - timedelta(hours=3),
    )
    db_session.add_all([t1, t2])
    db_session.flush()

    # Multiple predictions on T1 (must NOT fan-out suggestions!)
    db_session.add_all(
        [
            AiPrediction(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                model_name="clf",
                model_version="1.0",
                prediction_type="CLASSIFICATION",
                predicted_label="SHIPPING",
                manual_reviewed=False,
                created_at=now - timedelta(hours=4),
            ),
            AiPrediction(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                model_name="manual_review",
                model_version="human",
                prediction_type="CLASSIFICATION",
                predicted_label="SHIPPING",
                manual_reviewed=True,
                reviewed_by_user_id=UUID(agent_id),
                created_at=now - timedelta(hours=3),
            ),
            AiPrediction(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                model_name="sent",
                model_version="1.0",
                prediction_type="SENTIMENT",
                predicted_label="NEGATIVE",
                manual_reviewed=False,
                created_at=now - timedelta(hours=4),
            ),
        ]
    )

    # Suggestions:
    # T1: 1 ACCEPTED (+10m), 1 EDITED (+30m), 1 NO_RELEVANT_CONTEXT
    # T2: 1 REJECTED (invalid negative timestamp -> excluded from review_time!), 1 GENERATED (pending)
    s_base = now - timedelta(hours=2)
    db_session.add_all(
        [
            AiSuggestion(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                suggestion_content="S1",
                final_content="S1",
                source_references=[],
                embedding_model="gemini-embedding-001",
                generation_model="gemini-4-hydrogen",
                status="ACCEPTED",
                approved_by=UUID(agent_id),
                created_at=s_base,
                approved_at=s_base + timedelta(minutes=10),
            ),
            AiSuggestion(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                suggestion_content="S2",
                final_content="S2 edited",
                source_references=[],
                embedding_model="gemini-embedding-001",
                generation_model="gemini-4-hydrogen",
                status="EDITED",
                approved_by=UUID(agent_id),
                created_at=s_base,
                approved_at=s_base + timedelta(minutes=30),
            ),
            AiSuggestion(
                organization_id=UUID(ws_id),
                ticket_id=t1.id,
                suggestion_content="No ctx",
                source_references=[],
                embedding_model="gemini-embedding-001",
                generation_model="gemini-4-hydrogen",
                status="NO_RELEVANT_CONTEXT",
                created_at=s_base,
            ),
            AiSuggestion(
                organization_id=UUID(ws_id),
                ticket_id=t2.id,
                suggestion_content="S3",
                source_references=[],
                embedding_model="gemini-embedding-001",
                generation_model="gemini-4-hydrogen",
                status="REJECTED",
                approved_by=UUID(owner_id),
                created_at=s_base,
                approved_at=s_base - timedelta(minutes=5),  # invalid negative duration
            ),
            AiSuggestion(
                organization_id=UUID(ws_id),
                ticket_id=t2.id,
                suggestion_content="S4",
                source_references=[],
                embedding_model="gemini-embedding-001",
                generation_model="gemini-4-hydrogen",
                status="GENERATED",
                created_at=s_base,
            ),
        ]
    )
    db_session.commit()

    # 1. Owner sees ALL (5 total: 4 actionable, 3 reviewed, 1 pending, 1 no_ctx)
    res = client.get(f"/api/v1/workspaces/{ws_id}/analytics/ai/performance?preset=30d", headers=_headers(owner_token))
    assert res.status_code == 200
    d = res.json()
    assert d["scope"] == "ALL"
    sm = d["summary"]
    assert sm["total_suggestions"] == 5
    assert sm["actionable_suggestions"] == 4
    assert sm["reviewed_suggestions"] == 3
    assert sm["pending_suggestions"] == 1
    assert sm["accepted_suggestions"] == 1
    assert sm["edited_suggestions"] == 1
    assert sm["rejected_suggestions"] == 1
    assert sm["no_relevant_context_count"] == 1
    assert sm["review_rate"] == 75.0
    assert sm["acceptance_rate"] == 33.33
    assert sm["edit_rate"] == 33.33
    assert sm["rejection_rate"] == 33.33

    # Category breakdown: SHIPPING (3 total, 2 reviewed) & UNCLASSIFIED (2 total, 1 reviewed)
    cats = {c["label"]: c for c in d["by_category"]}
    assert cats["SHIPPING"]["total_suggestions"] == 3
    assert cats["SHIPPING"]["reviewed"] == 2
    assert cats["UNCLASSIFIED"]["total_suggestions"] == 2

    # Prediction review: 3 total (2 clf, 1 sent), 1 manually reviewed -> 33.33%
    pr = d["prediction_review"]
    assert pr["total_predictions"] == 3
    assert pr["total_classification_predictions"] == 2
    assert pr["total_sentiment_predictions"] == 1
    assert pr["manually_reviewed_predictions"] == 1
    assert pr["manual_review_coverage"] == 33.33
    assert pr["classification_review_coverage"] == 50.0
    assert pr["sentiment_review_coverage"] == 0.0

    # Review time: only S1 (+10m) & S2 (+30m) valid -> avg 20.0, median 20.0
    rt = d["review_time"]
    assert rt["reviewed_with_valid_timestamp_count"] == 2
    assert rt["avg_review_minutes"] == 20.0
    assert rt["median_review_minutes"] == 20.0
    assert rt["by_outcome"]["ACCEPTED"] == 10.0
    assert rt["by_outcome"]["EDITED"] == 30.0
    assert rt["by_outcome"]["REJECTED"] is None

    # 2. AGENT sees OWN scope (only T1 -> 3 total, 2 reviewed, 1 no_ctx)
    res_ag = client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/ai/performance?preset=30d", headers=_headers(agent_token)
    )
    assert res_ag.status_code == 200
    ag_d = res_ag.json()
    assert ag_d["scope"] == "OWN"
    assert ag_d["summary"]["total_suggestions"] == 3
    assert ag_d["summary"]["reviewed_suggestions"] == 2

    # 3. Cross-tenant isolation
    assert (
        client.get(
            f"/api/v1/workspaces/{ws_id}/analytics/ai/performance", headers=_headers(outsider_token)
        ).status_code
        == 403
    )
