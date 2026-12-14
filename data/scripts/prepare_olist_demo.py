"""Transform Olist raw data into isolated demo CSV samples for 3 CommerceOps AI workspaces.

Preserves data/raw/ as immutable and records full lineage in data/samples/lineage_manifest.json.
"""

import csv
import json
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from faker import Faker

RAW_DIR = Path("data/raw/kaggle_olist")
OUT_DIR = Path("data/samples")

CATEGORY_TO_WORKSPACE = {
    # TechGear VN (Electronics & Technology)
    "informatica_acessorios": "techgear-vn",
    "telefonia": "techgear-vn",
    "eletronicos": "techgear-vn",
    "consoles_games": "techgear-vn",
    "pc_gamer": "techgear-vn",
    "audio": "techgear-vn",
    "tablets_impressao_imagem": "techgear-vn",
    "telefonia_fixa": "techgear-vn",
    # Aura Fashion (Fashion & Apparel)
    "fashion_bolsas_e_acessorios": "aura-fashion",
    "relogios_presentes": "aura-fashion",
    "malas_acessorios": "aura-fashion",
    "fashion_calcados": "aura-fashion",
    "fashion_roupa_masculina": "aura-fashion",
    "fashion_roupa_feminina": "aura-fashion",
    "fashion_underwear_e_moda_praia": "aura-fashion",
    "fashion_esporte": "aura-fashion",
    "fashion_roupa_infanto_juvenil": "aura-fashion",
    # GlowSkin Cosmetics (Beauty & Cosmetics)
    "beleza_saude": "glowskin-cosmetics",
    "perfumaria": "glowskin-cosmetics",
}

OLIST_STATUS_MAP = {
    "created": "PENDING",
    "approved": "CONFIRMED",
    "invoiced": "PROCESSING",
    "processing": "PROCESSING",
    "shipped": "SHIPPED",
    "delivered": "DELIVERED",
    "canceled": "CANCELLED",
    "unavailable": "CANCELLED",
}


def main(max_orders_per_workspace: int = 30) -> None:
    fake = Faker("vi_VN")
    Faker.seed(42)

    # 1. Load category translations
    with open(RAW_DIR / "product_category_name_translation.csv", "r", encoding="utf-8-sig") as f:
        cat_en = {r["product_category_name"]: r["product_category_name_english"] for r in csv.DictReader(f)}

    # 2. Load products belonging to our 3 domains
    products: dict[str, dict] = {}
    with open(RAW_DIR / "olist_products_dataset.csv", "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            cat = r["product_category_name"]
            ws = CATEGORY_TO_WORKSPACE.get(cat)
            if ws:
                products[r["product_id"]] = {
                    "product_id": r["product_id"],
                    "category_pt": cat,
                    "category_en": cat_en.get(cat, cat),
                    "workspace": ws,
                }

    # 3. Group order items by order_id and keep only single-workspace orders
    order_items_by_order: dict[str, list[dict]] = defaultdict(list)
    with open(RAW_DIR / "olist_order_items_dataset.csv", "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            order_items_by_order[r["order_id"]].append(r)

    valid_orders_by_ws: dict[str, list[tuple[dict, list[dict]]]] = defaultdict(list)
    with open(RAW_DIR / "olist_orders_dataset.csv", "r", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            oid = r["order_id"]
            items = order_items_by_order.get(oid, [])
            if not items:
                continue
            item_workspaces = {products[it["product_id"]]["workspace"] for it in items if it["product_id"] in products}
            # Preserve integrity: only include orders where ALL items belong to the same target workspace
            if len(item_workspaces) != 1 or len(item_workspaces) == 0 or any(it["product_id"] not in products for it in items):
                continue
            ws = next(iter(item_workspaces))
            if len(valid_orders_by_ws[ws]) < max_orders_per_workspace:
                valid_orders_by_ws[ws].append((r, items))

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "source_dataset": "kaggle_olist (olistbr/brazilian-ecommerce)",
        "script": "data/scripts/prepare_olist_demo.py",
        "synthetic_fields": ["customer.full_name", "customer.email", "customer.phone", "customer.address", "customer.city", "product.name"],
        "notes": "Olist BRL prices and 2016-2018 timestamps preserved with BRL currency; customer PII replaced with Faker('vi_VN') synthetic data.",
        "workspaces": {},
    }

    for ws, ord_pairs in valid_orders_by_ws.items():
        ws_dir = OUT_DIR / ws
        ws_dir.mkdir(parents=True, exist_ok=True)

        ws_customers = {}
        ws_products = {}
        ws_orders = []
        ws_items = []

        for order_row, items in ord_pairs:
            cid = order_row["customer_id"]
            if cid not in ws_customers:
                name = fake.name()
                ws_customers[cid] = {
                    "external_id": cid,
                    "customer_code": f"OL-{cid[:8].upper()}",
                    "full_name": name,
                    "email": f"demo.{cid[:8]}@example.invalid",
                    "phone": fake.phone_number(),
                    "address": fake.street_address(),
                    "city": fake.city(),
                    "country": "VN",
                    "source": "olist_transformed_synthetic",
                }

            total = Decimal("0.00")
            for it in items:
                pid = it["product_id"]
                price = Decimal(it["price"]).quantize(Decimal("0.01"))
                total += price
                if pid not in ws_products:
                    pinfo = products[pid]
                    ws_products[pid] = {
                        "external_id": pid,
                        "sku": f"SKU-{pid[:8].upper()}",
                        "name": f"{pinfo['category_en'].replace('_', ' ').title()} ({pid[:6].upper()})",
                        "category": pinfo["category_en"],
                        "price": str(price),
                        "currency": "BRL",
                        "is_active": "true",
                        "source": "olist_transformed_synthetic",
                    }
                ws_items.append(
                    {
                        "order_number": f"ORD-{order_row['order_id'][:10].upper()}",
                        "product_sku": ws_products[pid]["sku"],
                        "quantity": "1",
                        "unit_price": str(price),
                    }
                )

            ws_orders.append(
                {
                    "external_id": order_row["order_id"],
                    "order_number": f"ORD-{order_row['order_id'][:10].upper()}",
                    "customer_external_id": cid,
                    "status": OLIST_STATUS_MAP.get(order_row["order_status"], "PENDING"),
                    "total_amount": str(total),
                    "currency": "BRL",
                    "order_date": order_row["order_purchase_timestamp"].replace(" ", "T") + "+00:00",
                    "source": "olist_transformed",
                }
            )

        def _write_csv(filename: str, rows: list[dict]) -> None:
            if not rows:
                return
            with open(ws_dir / filename, "w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                writer.writeheader()
                writer.writerows(rows)

        _write_csv("customers.csv", list(ws_customers.values()))
        _write_csv("products.csv", list(ws_products.values()))
        _write_csv("orders.csv", ws_orders)
        _write_csv("order_items.csv", ws_items)

        manifest["workspaces"][ws] = {
            "customers": len(ws_customers),
            "products": len(ws_products),
            "orders": len(ws_orders),
            "order_items": len(ws_items),
        }

    with open(OUT_DIR / "lineage_manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print("Generated Olist demo samples:", json.dumps(manifest["workspaces"], indent=2))


if __name__ == "__main__":
    main()
