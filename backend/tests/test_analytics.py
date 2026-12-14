from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.membership import Membership
from app.models.organization import Organization
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_message import TicketMessage
from app.models.user import User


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


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_analytics_empty_dataset_and_validation(client):
    _, token = _register_and_login(client, "owner-empty@example.com", "Owner Empty")
    ws = client.post(
        "/api/v1/workspaces",
        json={"name": "Empty WS", "slug": "empty-ws", "business_type": "ecommerce"},
        headers=_auth_headers(token),
    ).json()
    ws_id = ws["id"]

    overview = client.get(f"/api/v1/workspaces/{ws_id}/analytics/overview", headers=_auth_headers(token))
    assert overview.status_code == 200
    data = overview.json()
    assert data["total_tickets"] == 0
    assert data["first_response_rate"] == 0.0
    assert data["avg_first_response_minutes"] is None
    assert data["avg_resolution_minutes"] is None
    assert data["median_resolution_minutes"] is None

    trends = client.get(f"/api/v1/workspaces/{ws_id}/analytics/tickets/trends?preset=7d", headers=_auth_headers(token))
    assert trends.status_code == 200
    assert len(trends.json()["series"]) == 7

    insights = client.get(f"/api/v1/workspaces/{ws_id}/analytics/customers/insights", headers=_auth_headers(token))
    assert insights.status_code == 200
    assert insights.json()["total_active_customers"] == 0
    assert insights.json()["repeat_contact_rate"] == 0.0

    bad_range = client.get(
        f"/api/v1/workspaces/{ws_id}/analytics/overview?start_date=2026-12-10&end_date=2026-12-01",
        headers=_auth_headers(token),
    )
    assert bad_range.status_code == 422


def test_analytics_metrics_attribution_and_isolation(client, db_session: Session):
    owner_id, owner_token = _register_and_login(client, "owner-an@example.com", "Owner Analytics")
    agent_id, agent_token = _register_and_login(client, "agent-an@example.com", "Agent One")
    outsider_id, outsider_token = _register_and_login(client, "outsider-an@example.com", "Outsider")

    ws_a = client.post(
        "/api/v1/workspaces",
        json={"name": "TechGear Analytics", "slug": "techgear-an", "business_type": "electronics"},
        headers=_auth_headers(owner_token),
    ).json()
    ws_b = client.post(
        "/api/v1/workspaces",
        json={"name": "Other Store", "slug": "other-an", "business_type": "fashion"},
        headers=_auth_headers(outsider_token),
    ).json()
    ws_a_id = ws_a["id"]
    ws_b_id = ws_b["id"]

    # Add agent_id as AGENT in ws_a
    from uuid import UUID

    db_session.add(
        Membership(organization_id=UUID(ws_a_id), user_id=UUID(agent_id), role="AGENT")
    )
    cust_1 = Customer(organization_id=UUID(ws_a_id), full_name="Khach Hang 1", email="kh1@example.com")
    cust_2 = Customer(organization_id=UUID(ws_a_id), full_name="Khach Hang 2", email="kh2@example.com")
    cust_b = Customer(organization_id=UUID(ws_b_id), full_name="Khach B", email="khb@example.com")
    db_session.add_all([cust_1, cust_2, cust_b])
    db_session.flush()

    now = datetime.now(timezone.utc)
    t1_created = now - timedelta(days=2, hours=4)
    t2_created = now - timedelta(days=1, hours=3)
    t3_created = now - timedelta(days=1, hours=2)
    t_old_created = now - timedelta(days=45)

    # T1: assigned to agent_id, first public reply by owner_id at +30m (internal note at +10m must be ignored!), resolved at +120m
    t1 = Ticket(
        organization_id=UUID(ws_a_id),
        customer_id=cust_1.id,
        assigned_user_id=UUID(agent_id),
        subject="Loi don hang 1",
        description="Mo ta 1",
        priority="HIGH",
        category="SHIPPING",
        sentiment="NEGATIVE",
        status="RESOLVED",
        created_by_user_id=UUID(owner_id),
        created_at=t1_created,
        updated_at=t1_created + timedelta(minutes=120),
        resolved_at=t1_created + timedelta(minutes=120),
    )
    # T2: assigned to agent_id, first public reply by agent_id at +60m, resolved at +180m (and reopened once via event)
    t2 = Ticket(
        organization_id=UUID(ws_a_id),
        customer_id=cust_1.id,
        assigned_user_id=UUID(agent_id),
        subject="Hoi san pham 2",
        description="Mo ta 2",
        priority="MEDIUM",
        category="PRODUCT_INQUIRY",
        sentiment="NEUTRAL",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
        created_at=t2_created,
        updated_at=t2_created + timedelta(minutes=180),
        resolved_at=t2_created + timedelta(minutes=180),
    )
    # T3: unassigned, OPEN, no reply
    t3 = Ticket(
        organization_id=UUID(ws_a_id),
        customer_id=cust_2.id,
        assigned_user_id=None,
        subject="Chua xu ly",
        description="Mo ta 3",
        priority="URGENT",
        status="OPEN",
        created_by_user_id=UUID(owner_id),
        created_at=t3_created,
        updated_at=t3_created,
    )
    # T_old: outside 30d window
    t_old = Ticket(
        organization_id=UUID(ws_a_id),
        customer_id=cust_2.id,
        assigned_user_id=UUID(owner_id),
        subject="Ticket cu",
        description="Old",
        priority="LOW",
        status="CLOSED",
        created_by_user_id=UUID(owner_id),
        created_at=t_old_created,
        updated_at=t_old_created,
        resolved_at=t_old_created + timedelta(minutes=60),
    )
    # T_other_org: in ws_b
    t_b = Ticket(
        organization_id=UUID(ws_b_id),
        customer_id=cust_b.id,
        subject="Org B ticket",
        description="Secret",
        priority="HIGH",
        status="OPEN",
        created_by_user_id=UUID(outsider_id),
        created_at=t1_created,
        updated_at=t1_created,
    )
    db_session.add_all([t1, t2, t3, t_old, t_b])
    db_session.flush()

    db_session.add_all(
        [
            # Internal note at +10m MUST NOT count as first response
            TicketMessage(
                organization_id=UUID(ws_a_id),
                ticket_id=t1.id,
                sender_type="AGENT",
                sender_user_id=UUID(agent_id),
                content="Internal note",
                is_internal=True,
                created_at=t1_created + timedelta(minutes=10),
            ),
            # Customer follow-up at +15m MUST NOT count
            TicketMessage(
                organization_id=UUID(ws_a_id),
                ticket_id=t1.id,
                sender_type="CUSTOMER",
                sender_user_id=None,
                content="Customer ping",
                is_internal=False,
                created_at=t1_created + timedelta(minutes=15),
            ),
            # Owner public reply at +30m -> First Response = 30m, attributed to owner_id
            TicketMessage(
                organization_id=UUID(ws_a_id),
                ticket_id=t1.id,
                sender_type="AGENT",
                sender_user_id=UUID(owner_id),
                content="Public reply 1",
                is_internal=False,
                created_at=t1_created + timedelta(minutes=30),
            ),
            # Agent public reply at +60m on T2 -> First Response = 60m, attributed to agent_id
            TicketMessage(
                organization_id=UUID(ws_a_id),
                ticket_id=t2.id,
                sender_type="AGENT",
                sender_user_id=UUID(agent_id),
                content="Public reply 2",
                is_internal=False,
                created_at=t2_created + timedelta(minutes=60),
            ),
            # Reopened event on T2
            TicketEvent(
                organization_id=UUID(ws_a_id),
                ticket_id=t2.id,
                actor_user_id=UUID(owner_id),
                event_type="STATUS_CHANGED",
                previous_value="RESOLVED",
                new_value="OPEN",
                created_at=t2_created + timedelta(minutes=200),
            ),
        ]
    )
    db_session.commit()

    # 1. Overview (preset=30d -> t1, t2, t3)
    ov = client.get(f"/api/v1/workspaces/{ws_a_id}/analytics/overview?preset=30d", headers=_auth_headers(owner_token))
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["total_tickets"] == 3
    assert ov_data["open_tickets"] == 2
    assert ov_data["resolved_tickets"] == 1
    assert ov_data["reopened_tickets"] == 1
    assert ov_data["unassigned_tickets"] == 1
    assert ov_data["first_response_count"] == 2
    assert ov_data["avg_first_response_minutes"] == 45.0  # (30 + 60) / 2
    assert ov_data["avg_resolution_minutes"] == 150.0  # (120 + 180) / 2
    assert ov_data["median_resolution_minutes"] == 150.0

    # 2. Agent performance: Owner sees both Owner (first responder on T1) & Agent (assigned/resolved T1+T2, first responder T2)
    ap_owner = client.get(
        f"/api/v1/workspaces/{ws_a_id}/analytics/agents/performance?preset=30d",
        headers=_auth_headers(owner_token),
    )
    assert ap_owner.status_code == 200
    ap_data = ap_owner.json()
    assert ap_data["scope"] == "ALL"
    assert ap_data["unassigned_tickets_in_range"] == 1
    by_uid = {a["user_id"]: a for a in ap_data["agents"]}
    assert by_uid[owner_id]["assigned_tickets"] == 0
    assert by_uid[owner_id]["first_responded_tickets"] == 1
    assert by_uid[owner_id]["avg_first_response_minutes"] == 30.0
    assert by_uid[agent_id]["assigned_tickets"] == 2
    assert by_uid[agent_id]["resolved_assigned_tickets"] == 2
    assert by_uid[agent_id]["avg_resolution_minutes_assigned"] == 150.0
    assert by_uid[agent_id]["first_responded_tickets"] == 1
    assert by_uid[agent_id]["avg_first_response_minutes"] == 60.0

    # 3. RBAC for AGENT: own scope only on agents/performance, 403 on customers/insights
    ap_agent = client.get(
        f"/api/v1/workspaces/{ws_a_id}/analytics/agents/performance?preset=30d",
        headers=_auth_headers(agent_token),
    )
    assert ap_agent.status_code == 200
    assert ap_agent.json()["scope"] == "OWN"
    assert len(ap_agent.json()["agents"]) == 1
    assert ap_agent.json()["agents"][0]["user_id"] == agent_id

    ci_agent = client.get(
        f"/api/v1/workspaces/{ws_a_id}/analytics/customers/insights?preset=30d",
        headers=_auth_headers(agent_token),
    )
    assert ci_agent.status_code == 403

    # 4. Customer insights (Owner): cust_1 has 2 tickets, cust_2 has 1 ticket -> 50% repeat contact rate
    ci_owner = client.get(
        f"/api/v1/workspaces/{ws_a_id}/analytics/customers/insights?preset=30d",
        headers=_auth_headers(owner_token),
    )
    assert ci_owner.status_code == 200
    ci_data = ci_owner.json()
    assert ci_data["total_active_customers"] == 2
    assert ci_data["repeat_customers"] == 1
    assert ci_data["repeat_contact_rate"] == 50.0

    # 5. Distribution & Trends
    dist = client.get(
        f"/api/v1/workspaces/{ws_a_id}/analytics/tickets/distribution?preset=30d",
        headers=_auth_headers(owner_token),
    )
    assert dist.status_code == 200
    assert dist.json()["total_tickets"] == 3

    # 6. Cross-tenant isolation: outsider cannot query ws_a
    cross = client.get(f"/api/v1/workspaces/{ws_a_id}/analytics/overview", headers=_auth_headers(outsider_token))
    assert cross.status_code == 403
