from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.order import Order
from app.models.product import Product
from app.models.ticket import Ticket
from app.schemas.dashboard import DashboardSummaryResponse
from app.schemas.ticket import TicketResponse


def get_dashboard_summary(db: Session, organization_id: UUID) -> DashboardSummaryResponse:
    """Compute workspace summary metrics directly from database COUNT queries."""
    customers_count = (
        db.scalar(select(func.count()).select_from(Customer).where(Customer.organization_id == organization_id))
        or 0
    )
    products_count = (
        db.scalar(select(func.count()).select_from(Product).where(Product.organization_id == organization_id))
        or 0
    )
    orders_count = (
        db.scalar(select(func.count()).select_from(Order).where(Order.organization_id == organization_id))
        or 0
    )
    tickets_count = (
        db.scalar(select(func.count()).select_from(Ticket).where(Ticket.organization_id == organization_id))
        or 0
    )
    open_tickets_count = (
        db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.organization_id == organization_id, Ticket.status.in_(["OPEN", "IN_PROGRESS", "PENDING"]))
        )
        or 0
    )
    resolved_tickets_count = (
        db.scalar(
            select(func.count())
            .select_from(Ticket)
            .where(Ticket.organization_id == organization_id, Ticket.status.in_(["RESOLVED", "CLOSED"]))
        )
        or 0
    )

    recent_rows = db.execute(
        select(Ticket, Customer.full_name)
        .join(Customer, Customer.id == Ticket.customer_id)
        .where(Ticket.organization_id == organization_id)
        .order_by(Ticket.created_at.desc())
        .limit(5)
    ).all()

    recent_tickets = []
    for ticket, customer_name in recent_rows:
        resp = TicketResponse.model_validate(ticket)
        resp.customer_name = customer_name
        recent_tickets.append(resp)

    return DashboardSummaryResponse(
        customers_count=customers_count,
        products_count=products_count,
        orders_count=orders_count,
        tickets_count=tickets_count,
        open_tickets_count=open_tickets_count,
        resolved_tickets_count=resolved_tickets_count,
        recent_tickets=recent_tickets,
    )
