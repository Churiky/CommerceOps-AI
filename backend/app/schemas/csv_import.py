from typing import Any, Literal

from pydantic import BaseModel

CsvEntityType = Literal["customers", "products", "orders", "order_items"]


class CsvRowError(BaseModel):
    row_number: int
    error: str


class CsvImportSummaryResponse(BaseModel):
    entity_type: CsvEntityType
    dry_run: bool
    total_rows: int
    imported_rows: int
    failed_rows: int
    skipped_rows: int
    preview_rows: list[dict[str, Any]] = []
    errors: list[CsvRowError] = []
