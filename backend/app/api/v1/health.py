from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.database import check_db_status

router = APIRouter(tags=["system"])


@router.get("/health")
def health_liveness() -> dict[str, str]:
    """Liveness check: confirms the FastAPI process is running."""
    return {"status": "ok"}


@router.get("/health/ready")
def health_readiness():
    """Readiness check: confirms required dependencies (Cloud PostgreSQL) are reachable."""
    db_status = check_db_status()
    if db_status != "connected":
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "not_ready", "database": db_status},
        )
    return {"status": "ready", "database": db_status}
