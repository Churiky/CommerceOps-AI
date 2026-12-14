from uuid import UUID

from fastapi import APIRouter, Depends, File, Query, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import require_workspace_role
from app.models.membership import Membership
from app.schemas.csv_import import CsvEntityType, CsvImportSummaryResponse
from app.services.csv_import_service import MAX_CSV_BYTES, process_csv_import

router = APIRouter(prefix="/workspaces/{workspace_id}/imports", tags=["imports"])


@router.post("/csv", response_model=CsvImportSummaryResponse)
async def import_csv_endpoint(
    workspace_id: UUID,
    entity_type: CsvEntityType = Query(...),
    dry_run: bool = Query(default=True),
    file: UploadFile = File(...),
    membership: Membership = Depends(require_workspace_role("OWNER", "ADMIN", "MANAGER")),
    db: Session = Depends(get_db),
) -> CsvImportSummaryResponse:
    raw_bytes = await file.read(MAX_CSV_BYTES + 1)
    return process_csv_import(db, membership.organization_id, entity_type, raw_bytes, dry_run=dry_run)
