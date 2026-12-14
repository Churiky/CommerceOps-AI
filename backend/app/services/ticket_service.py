from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.membership import Membership
from app.models.order import Order
from app.models.ticket import Ticket
from app.models.ticket_event import TicketEvent
from app.models.ticket_message import TicketMessage
from app.schemas.customer import CustomerResponse
from app.schemas.order import OrderResponse
from app.schemas.ticket import (
    TicketAssignRequest,
    TicketCreateRequest,
    TicketDetailResponse,
    TicketEventResponse,
    TicketListResponse,
    TicketMessageCreateRequest,
    TicketMessageResponse,
    TicketResponse,
    TicketUpdateRequest,
)
from app.services.routing_service import auto_assign_new_ticket
from app.services.sla_service import (
    apply_sla_snapshot_for_new_ticket,
    build_ticket_sla_item,
    update_sla_on_priority_change,
)


def _get_ticket_or_404(db: Session, organization_id: UUID, ticket_id: UUID) -> Ticket:
    ticket = db.scalar(
        select(Ticket).where(Ticket.id == ticket_id, Ticket.organization_id == organization_id)
    )
    if ticket is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Ticket not found.")
    return ticket


def create_ticket(
    db: Session, organization_id: UUID, actor_user_id: UUID, payload: TicketCreateRequest
) -> TicketDetailResponse:
    customer = db.scalar(
        select(Customer).where(
            Customer.id == payload.customer_id,
            Customer.organization_id == organization_id,
        )
    )
    if customer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Customer not found in this workspace.",
        )

    if payload.order_id is not None:
        order = db.scalar(
            select(Order).where(
                Order.id == payload.order_id,
                Order.organization_id == organization_id,
            )
        )
        if order is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Order does not exist in this workspace.",
            )

    if payload.assigned_user_id is not None:
        assignee = db.scalar(
            select(Membership).where(
                Membership.organization_id == organization_id,
                Membership.user_id == payload.assigned_user_id,
            )
        )
        if assignee is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Assigned user is not a member of this workspace.",
            )

    ticket = Ticket(
        organization_id=organization_id,
        customer_id=customer.id,
        order_id=payload.order_id,
        assigned_user_id=payload.assigned_user_id,
        subject=payload.subject,
        description=payload.description,
        priority=payload.priority,
        status="OPEN",
        source=payload.source,
        created_by_user_id=actor_user_id,
    )
    db.add(ticket)
    try:
        db.flush()
        apply_sla_snapshot_for_new_ticket(db, ticket)
        auto_assign_new_ticket(db, ticket, actor_user_id)
        db.add(
            TicketEvent(
                organization_id=organization_id,
                ticket_id=ticket.id,
                actor_user_id=actor_user_id,
                event_type="TICKET_CREATED",
                new_value="OPEN",
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        raise

    return get_ticket_detail(db, organization_id, ticket.id)


def list_tickets(
    db: Session,
    organization_id: UUID,
    search: str | None = None,
    status_filter: str | None = None,
    priority_filter: str | None = None,
    assigned_user_id: UUID | None = None,
    customer_id: UUID | None = None,
    sort_by: str = "created_at",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
    unassigned: bool = False,
    category_filter: str | None = None,
    sla_status: str | None = None,
) -> TicketListResponse:
    stmt = (
        select(Ticket, Customer.full_name)
        .join(Customer, Customer.id == Ticket.customer_id)
        .where(Ticket.organization_id == organization_id)
    )
    count_stmt = select(func.count()).select_from(Ticket).where(Ticket.organization_id == organization_id)

    if search:
        pattern = f"%{search.strip()}%"
        cond = or_(Ticket.subject.ilike(pattern), Ticket.description.ilike(pattern))
        stmt = stmt.where(cond)
        count_stmt = count_stmt.where(cond)
    if status_filter:
        stmt = stmt.where(Ticket.status == status_filter)
        count_stmt = count_stmt.where(Ticket.status == status_filter)
    if priority_filter:
        stmt = stmt.where(Ticket.priority == priority_filter)
        count_stmt = count_stmt.where(Ticket.priority == priority_filter)
    if category_filter:
        stmt = stmt.where(Ticket.category == category_filter)
        count_stmt = count_stmt.where(Ticket.category == category_filter)
    if unassigned:
        stmt = stmt.where(Ticket.assigned_user_id.is_(None))
        count_stmt = count_stmt.where(Ticket.assigned_user_id.is_(None))
    elif assigned_user_id:
        stmt = stmt.where(Ticket.assigned_user_id == assigned_user_id)
        count_stmt = count_stmt.where(Ticket.assigned_user_id == assigned_user_id)
    if customer_id:
        stmt = stmt.where(Ticket.customer_id == customer_id)
        count_stmt = count_stmt.where(Ticket.customer_id == customer_id)

    sort_col = Ticket.updated_at if sort_by == "updated_at" else Ticket.created_at
    stmt = stmt.order_by(sort_col.asc() if sort_dir == "asc" else sort_col.desc())

    if sla_status:
        all_rows = db.execute(stmt).all()
        filtered_items: list[TicketResponse] = []
        for ticket, customer_name in all_rows:
            sla_item = build_ticket_sla_item(ticket, customer_name=customer_name)
            if sla_item.overall_status == sla_status:
                resp = TicketResponse.model_validate(ticket)
                resp.customer_name = customer_name
                filtered_items.append(resp)
        total = len(filtered_items)
        start = (page - 1) * page_size
        return TicketListResponse(
            items=filtered_items[start : start + page_size],
            total=total,
            page=page,
            page_size=page_size,
        )

    total = db.scalar(count_stmt) or 0
    rows = db.execute(stmt.offset((page - 1) * page_size).limit(page_size)).all()

    items = []
    for ticket, customer_name in rows:
        resp = TicketResponse.model_validate(ticket)
        resp.customer_name = customer_name
        items.append(resp)
    return TicketListResponse(items=items, total=total, page=page, page_size=page_size)


def get_ticket_detail(db: Session, organization_id: UUID, ticket_id: UUID) -> TicketDetailResponse:
    ticket = _get_ticket_or_404(db, organization_id, ticket_id)
    customer = db.scalar(
        select(Customer).where(Customer.id == ticket.customer_id, Customer.organization_id == organization_id)
    )
    order = (
        db.scalar(
            select(Order).where(Order.id == ticket.order_id, Order.organization_id == organization_id)
        )
        if ticket.order_id
        else None
    )
    messages = db.scalars(
        select(TicketMessage)
        .where(TicketMessage.ticket_id == ticket.id, TicketMessage.organization_id == organization_id)
        .order_by(TicketMessage.created_at.asc())
    ).all()
    events = db.scalars(
        select(TicketEvent)
        .where(TicketEvent.ticket_id == ticket.id, TicketEvent.organization_id == organization_id)
        .order_by(TicketEvent.created_at.asc())
    ).all()

    resp = TicketDetailResponse.model_validate(ticket)
    resp.customer = CustomerResponse.model_validate(customer) if customer else None
    resp.customer_name = customer.full_name if customer else None
    resp.order = OrderResponse.model_validate(order) if order else None
    resp.messages = [TicketMessageResponse.model_validate(m) for m in messages]
    resp.events = [TicketEventResponse.model_validate(e) for e in events]
    return resp


def update_ticket(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
    payload: TicketUpdateRequest,
) -> TicketDetailResponse:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    # AGENT can only modify tickets assigned to them
    if membership.role == "AGENT" and ticket.assigned_user_id != membership.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agents can only edit tickets assigned to them.",
        )

    if payload.subject is not None:
        ticket.subject = payload.subject.strip()
    if payload.description is not None:
        ticket.description = payload.description.strip()

    if payload.priority is not None and payload.priority != ticket.priority:
        db.add(
            TicketEvent(
                organization_id=membership.organization_id,
                ticket_id=ticket.id,
                actor_user_id=membership.user_id,
                event_type="PRIORITY_CHANGED",
                previous_value=ticket.priority,
                new_value=payload.priority,
            )
        )
        ticket.priority = payload.priority
        update_sla_on_priority_change(db, ticket, payload.priority, membership.user_id)

    if payload.status is not None and payload.status != ticket.status:
        prev_status = ticket.status
        ticket.status = payload.status
        if payload.status == "RESOLVED" and ticket.resolved_at is None:
            ticket.resolved_at = datetime.now(timezone.utc)
        event_type = (
            "TICKET_RESOLVED"
            if payload.status == "RESOLVED"
            else "TICKET_CLOSED"
            if payload.status == "CLOSED"
            else "STATUS_CHANGED"
        )
        db.add(
            TicketEvent(
                organization_id=membership.organization_id,
                ticket_id=ticket.id,
                actor_user_id=membership.user_id,
                event_type=event_type,
                previous_value=prev_status,
                new_value=payload.status,
            )
        )

    db.commit()
    return get_ticket_detail(db, membership.organization_id, ticket.id)


def assign_ticket(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
    payload: TicketAssignRequest,
) -> TicketDetailResponse:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    if payload.assigned_user_id is not None:
        target = db.scalar(
            select(Membership).where(
                Membership.organization_id == membership.organization_id,
                Membership.user_id == payload.assigned_user_id,
            )
        )
        if target is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot assign ticket to a user outside this workspace.",
            )

    prev = str(ticket.assigned_user_id) if ticket.assigned_user_id else None
    new_val = str(payload.assigned_user_id) if payload.assigned_user_id else None
    ticket.assigned_user_id = payload.assigned_user_id
    db.add(
        TicketEvent(
            organization_id=membership.organization_id,
            ticket_id=ticket.id,
            actor_user_id=membership.user_id,
            event_type="ASSIGNED",
            previous_value=prev,
            new_value=new_val,
        )
    )
    db.commit()
    return get_ticket_detail(db, membership.organization_id, ticket.id)


def list_ticket_messages(
    db: Session, organization_id: UUID, ticket_id: UUID
) -> list[TicketMessageResponse]:
    _get_ticket_or_404(db, organization_id, ticket_id)
    rows = db.scalars(
        select(TicketMessage)
        .where(TicketMessage.ticket_id == ticket_id, TicketMessage.organization_id == organization_id)
        .order_by(TicketMessage.created_at.asc())
    ).all()
    return [TicketMessageResponse.model_validate(r) for r in rows]


def add_ticket_message(
    db: Session,
    membership: Membership,
    ticket_id: UUID,
    payload: TicketMessageCreateRequest,
) -> TicketMessageResponse:
    ticket = _get_ticket_or_404(db, membership.organization_id, ticket_id)
    now = datetime.now(timezone.utc)
    msg = TicketMessage(
        organization_id=membership.organization_id,
        ticket_id=ticket.id,
        sender_type=payload.sender_type,
        sender_user_id=membership.user_id if payload.sender_type == "AGENT" else None,
        content=payload.content,
        is_internal=payload.is_internal,
        created_at=now,
    )
    if payload.sender_type == "AGENT" and not payload.is_internal and ticket.first_response_at is None:
        ticket.first_response_at = now
    db.add(msg)
    db.add(
        TicketEvent(
            organization_id=membership.organization_id,
            ticket_id=ticket.id,
            actor_user_id=membership.user_id,
            event_type="INTERNAL_NOTE_ADDED" if payload.is_internal else "MESSAGE_ADDED",
            new_value=payload.sender_type,
        )
    )
    db.commit()
    db.refresh(msg)
    return TicketMessageResponse.model_validate(msg)


def list_ticket_events(
    db: Session, organization_id: UUID, ticket_id: UUID
) -> list[TicketEventResponse]:
    _get_ticket_or_404(db, organization_id, ticket_id)
    rows = db.scalars(
        select(TicketEvent)
        .where(TicketEvent.ticket_id == ticket_id, TicketEvent.organization_id == organization_id)
        .order_by(TicketEvent.created_at.asc())
    ).all()
    return [TicketEventResponse.model_validate(r) for r in rows]
