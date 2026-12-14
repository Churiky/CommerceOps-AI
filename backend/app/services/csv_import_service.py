import csv
import io
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.customer import Customer
from app.models.order import ORDER_STATUSES, Order
from app.models.order_item import OrderItem
from app.models.product import Product
from app.schemas.csv_import import CsvEntityType, CsvImportSummaryResponse, CsvRowError

MAX_CSV_BYTES = 2 * 1024 * 1024  # 2 MB
MAX_CSV_ROWS = 5000
MAX_REPORTED_ERRORS = 50

REQUIRED_HEADERS: dict[CsvEntityType, set[str]] = {
    "customers": {"full_name"},
    "products": {"name", "price"},
    "orders": {"order_number", "customer_external_id", "status", "total_amount"},
    "order_items": {"order_number", "product_sku", "quantity", "unit_price"},
}


def process_csv_import(
    db: Session,
    organization_id: UUID,
    entity_type: CsvEntityType,
    raw_bytes: bytes,
    dry_run: bool = True,
) -> CsvImportSummaryResponse:
    if len(raw_bytes) > MAX_CSV_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"CSV file exceeds maximum size of {MAX_CSV_BYTES // (1024 * 1024)} MB.",
        )

    try:
        text_stream = io.StringIO(raw_bytes.decode("utf-8-sig"))
    except UnicodeDecodeError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="CSV file must be UTF-8 encoded.",
        )

    reader = csv.DictReader(text_stream)
    if not reader.fieldnames:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="CSV header is missing.")

    headers = {h.strip() for h in reader.fieldnames if h}
    missing_headers = REQUIRED_HEADERS[entity_type] - headers
    if missing_headers:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Missing required CSV headers: {', '.join(sorted(missing_headers))}",
        )

    errors: list[CsvRowError] = []
    preview_rows: list[dict] = []
    total_rows = 0
    imported_rows = 0
    failed_rows = 0
    skipped_rows = 0

    def _add_error(row_num: int, msg: str) -> None:
        if len(errors) < MAX_REPORTED_ERRORS:
            errors.append(CsvRowError(row_number=row_num, error=msg))

    # Pre-load existing workspace keys for fast duplicate / FK checks without loading full tables
    existing_cust_ext = (
        set(
            db.scalars(
                select(Customer.external_id).where(
                    Customer.organization_id == organization_id, Customer.external_id.is_not(None)
                )
            ).all()
        )
        if entity_type == "customers"
        else set()
    )
    existing_cust_email = (
        set(
            db.scalars(
                select(Customer.email).where(
                    Customer.organization_id == organization_id, Customer.email.is_not(None)
                )
            ).all()
        )
        if entity_type == "customers"
        else set()
    )
    existing_skus = (
        set(
            db.scalars(
                select(Product.sku).where(
                    Product.organization_id == organization_id, Product.sku.is_not(None)
                )
            ).all()
        )
        if entity_type == "products"
        else set()
    )
    customer_by_ext = (
        {
            ext: cid
            for ext, cid in db.execute(
                select(Customer.external_id, Customer.id).where(
                    Customer.organization_id == organization_id, Customer.external_id.is_not(None)
                )
            ).all()
        }
        if entity_type == "orders"
        else {}
    )
    existing_order_nums = (
        set(
            db.scalars(select(Order.order_number).where(Order.organization_id == organization_id)).all()
        )
        if entity_type == "orders"
        else set()
    )
    order_by_num = (
        {
            num: oid
            for num, oid in db.execute(
                select(Order.order_number, Order.id).where(Order.organization_id == organization_id)
            ).all()
        }
        if entity_type == "order_items"
        else {}
    )
    product_by_sku = (
        {
            sku: pid
            for sku, pid in db.execute(
                select(Product.sku, Product.id).where(
                    Product.organization_id == organization_id, Product.sku.is_not(None)
                )
            ).all()
        }
        if entity_type == "order_items"
        else {}
    )

    to_insert: list = []

    for idx, raw_row in enumerate(reader, start=2):
        total_rows += 1
        if total_rows > MAX_CSV_ROWS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"CSV exceeds maximum of {MAX_CSV_ROWS} rows per import.",
            )
        row = {k.strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw_row.items() if k}
        if len(preview_rows) < 10:
            preview_rows.append(row)

        if entity_type == "customers":
            full_name = row.get("full_name", "")
            if not full_name:
                failed_rows += 1
                _add_error(idx, "full_name is required.")
                continue
            email = row.get("email", "").lower() or None
            ext_id = row.get("external_id") or None
            if ext_id and ext_id in existing_cust_ext:
                skipped_rows += 1
                _add_error(idx, f"Duplicate external_id '{ext_id}'.")
                continue
            if email and email in existing_cust_email:
                skipped_rows += 1
                _add_error(idx, f"Duplicate email '{email}'.")
                continue
            if ext_id:
                existing_cust_ext.add(ext_id)
            if email:
                existing_cust_email.add(email)
            to_insert.append(
                Customer(
                    organization_id=organization_id,
                    customer_code=row.get("customer_code") or None,
                    full_name=full_name,
                    email=email,
                    phone=row.get("phone") or None,
                    address=row.get("address") or None,
                    city=row.get("city") or None,
                    country=row.get("country") or "VN",
                    external_id=ext_id,
                    source=row.get("source") or "csv_import",
                )
            )
            imported_rows += 1

        elif entity_type == "products":
            name = row.get("name", "")
            sku = row.get("sku") or None
            if not name:
                failed_rows += 1
                _add_error(idx, "name is required.")
                continue
            if sku and sku in existing_skus:
                skipped_rows += 1
                _add_error(idx, f"Duplicate SKU '{sku}'.")
                continue
            try:
                price = Decimal(row.get("price", ""))
                if price < 0:
                    raise InvalidOperation()
            except InvalidOperation:
                failed_rows += 1
                _add_error(idx, "Invalid non-negative price.")
                continue
            if sku:
                existing_skus.add(sku)
            currency = (row.get("currency") or "VND").upper()[:3]
            to_insert.append(
                Product(
                    organization_id=organization_id,
                    sku=sku,
                    name=name,
                    description=row.get("description") or None,
                    category=row.get("category") or None,
                    price=price,
                    currency=currency,
                    is_active=(row.get("is_active", "true").lower() != "false"),
                    external_id=row.get("external_id") or None,
                    source=row.get("source") or "csv_import",
                )
            )
            imported_rows += 1

        elif entity_type == "orders":
            order_number = row.get("order_number", "")
            cust_ext = row.get("customer_external_id", "")
            order_status = (row.get("status") or "PENDING").upper()
            if not order_number or not cust_ext:
                failed_rows += 1
                _add_error(idx, "order_number and customer_external_id are required.")
                continue
            if order_number in existing_order_nums:
                skipped_rows += 1
                _add_error(idx, f"Duplicate order_number '{order_number}'.")
                continue
            if cust_ext not in customer_by_ext:
                failed_rows += 1
                _add_error(idx, f"Customer external_id '{cust_ext}' not found in workspace.")
                continue
            if order_status not in ORDER_STATUSES:
                failed_rows += 1
                _add_error(idx, f"Invalid order status '{order_status}'.")
                continue
            try:
                total_amount = Decimal(row.get("total_amount", ""))
                if total_amount < 0:
                    raise InvalidOperation()
            except InvalidOperation:
                failed_rows += 1
                _add_error(idx, "Invalid non-negative total_amount.")
                continue
            existing_order_nums.add(order_number)
            order_date = datetime.now(timezone.utc)
            if row.get("order_date"):
                try:
                    order_date = datetime.fromisoformat(row["order_date"])
                except ValueError:
                    failed_rows += 1
                    _add_error(idx, "Invalid ISO order_date.")
                    continue
            to_insert.append(
                Order(
                    organization_id=organization_id,
                    customer_id=customer_by_ext[cust_ext],
                    order_number=order_number,
                    status=order_status,
                    total_amount=total_amount,
                    currency=(row.get("currency") or "VND").upper()[:3],
                    order_date=order_date,
                    external_id=row.get("external_id") or None,
                    source=row.get("source") or "csv_import",
                )
            )
            imported_rows += 1

        elif entity_type == "order_items":
            order_number = row.get("order_number", "")
            sku = row.get("product_sku", "")
            if order_number not in order_by_num:
                failed_rows += 1
                _add_error(idx, f"Order '{order_number}' not found in workspace.")
                continue
            if sku not in product_by_sku:
                failed_rows += 1
                _add_error(idx, f"Product SKU '{sku}' not found in workspace.")
                continue
            try:
                qty = int(row.get("quantity", ""))
                unit_price = Decimal(row.get("unit_price", ""))
                if qty <= 0 or unit_price < 0:
                    raise ValueError()
            except (ValueError, InvalidOperation):
                failed_rows += 1
                _add_error(idx, "quantity must be > 0 and unit_price >= 0.")
                continue
            subtotal = (unit_price * Decimal(qty)).quantize(Decimal("0.01"))
            to_insert.append(
                OrderItem(
                    organization_id=organization_id,
                    order_id=order_by_num[order_number],
                    product_id=product_by_sku[sku],
                    quantity=qty,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
            )
            imported_rows += 1

    if not dry_run and to_insert:
        try:
            db.add_all(to_insert)
            db.commit()
        except Exception as exc:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Import transaction failed: {type(exc).__name__}",
            )

    return CsvImportSummaryResponse(
        entity_type=entity_type,
        dry_run=dry_run,
        total_rows=total_rows,
        imported_rows=0 if dry_run else imported_rows,
        failed_rows=failed_rows,
        skipped_rows=skipped_rows,
        preview_rows=preview_rows,
        errors=errors,
    )
