from fastapi import APIRouter

from app.api.v1.ai import router as ai_router
from app.api.v1.analytics import router as analytics_router
from app.api.v1.auth import router as auth_router
from app.api.v1.customers import router as customers_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.health import router as health_router
from app.api.v1.imports import router as imports_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.knowledge import router as knowledge_router
from app.api.v1.orders import router as orders_router
from app.api.v1.products import router as products_router
from app.api.v1.routing import router as routing_router
from app.api.v1.sla import router as sla_router
from app.api.v1.tickets import router as tickets_router
from app.api.v1.workspaces import router as workspaces_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(workspaces_router)
api_router.include_router(dashboard_router)
api_router.include_router(customers_router)
api_router.include_router(products_router)
api_router.include_router(orders_router)
api_router.include_router(tickets_router)
api_router.include_router(ai_router)
api_router.include_router(knowledge_router)
api_router.include_router(jobs_router)
api_router.include_router(imports_router)
api_router.include_router(analytics_router)
api_router.include_router(sla_router)
api_router.include_router(routing_router)
