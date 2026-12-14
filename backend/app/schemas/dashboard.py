from pydantic import BaseModel

from app.schemas.ticket import TicketResponse


class DashboardSummaryResponse(BaseModel):
    customers_count: int
    products_count: int
    orders_count: int
    tickets_count: int
    open_tickets_count: int
    resolved_tickets_count: int
    recent_tickets: list[TicketResponse] = []
