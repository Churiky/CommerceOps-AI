from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import func, select
from sqlalchemy.orm import sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
for p in (str(REPO_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(BACKEND_DIR / ".env")

from ai.embeddings.gemini_client import GeminiEmbeddingClient  # noqa: E402
from ai.rag.ingestion import compute_sha256, extract_and_chunk  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import get_engine  # noqa: E402
from app.models.knowledge_chunk import KnowledgeChunk  # noqa: E402
from app.models.knowledge_document import KnowledgeDocument  # noqa: E402
from app.models.organization import Organization  # noqa: E402
from app.services.knowledge_service import index_document_bytes  # noqa: E402

DEMO_WORKSPACES = [
    ("techgear-vn", "TechGear VN", "Electronics & Technology"),
    ("aura-fashion", "Aura Fashion", "Fashion & Apparel"),
    ("glowskin-cosmetics", "GlowSkin Cosmetics", "Beauty & Cosmetics"),
]


def ensure_demo_organizations(db) -> dict[str, Organization]:
    orgs: dict[str, Organization] = {}
    for slug, name, biz_type in DEMO_WORKSPACES:
        org = db.execute(select(Organization).where(Organization.slug == slug)).scalar_one_or_none()
        if org is None:
            org = Organization(name=name, slug=slug, business_type=biz_type)
            db.add(org)
            db.flush()
        orgs[slug] = org
    db.commit()
    return orgs


def ingest_all_workspaces() -> dict[str, Any]:
    settings = get_settings()
    engine = get_engine()
    if engine is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    client = GeminiEmbeddingClient(
        api_key=settings.gemini_api_key,
        model_id=settings.gemini_embedding_model,
        expected_dimension=settings.gemini_embedding_dimension,
    )

    stats: dict[str, Any] = {
        "total_documents": 0,
        "documents_indexed": 0,
        "documents_skipped": 0,
        "documents_failed": 0,
        "total_chunks": 0,
        "embedding_requests": 0,
        "chunk_word_counts": [],
        "workspaces": {},
    }

    try:
        with SessionLocal() as db:
            orgs = ensure_demo_organizations(db)
            kb_root = REPO_ROOT / "data" / "knowledge_base"
            for slug, org in orgs.items():
                ws_dir = kb_root / slug
                ws_stats = {"indexed": 0, "skipped": 0, "failed": 0, "chunks": 0}
                for md_file in sorted(ws_dir.glob("*.md")):
                    stats["total_documents"] += 1
                    raw_bytes = md_file.read_bytes()
                    raw_text = raw_bytes.decode("utf-8")
                    if "Demo policy" not in raw_text:
                        raise ValueError(f"{md_file} is missing required demo policy disclaimer.")

                    checksum = compute_sha256(raw_bytes)
                    existing = db.execute(
                        select(KnowledgeDocument).where(
                            KnowledgeDocument.organization_id == org.id,
                            KnowledgeDocument.checksum == checksum,
                            KnowledgeDocument.status == "INDEXED",
                            KnowledgeDocument.is_active_version.is_(True),
                        )
                    ).scalar_one_or_none()

                    if existing is not None:
                        c_count = (
                            db.execute(
                                select(func.count(KnowledgeChunk.id)).where(
                                    KnowledgeChunk.document_id == existing.id,
                                    KnowledgeChunk.document_version == existing.version,
                                )
                            ).scalar()
                            or 0
                        )
                        stats["documents_skipped"] += 1
                        ws_stats["skipped"] += 1
                        ws_stats["chunks"] += int(c_count)
                        stats["total_chunks"] += int(c_count)
                        continue

                    max_ver = (
                        db.execute(
                            select(func.max(KnowledgeDocument.version)).where(
                                KnowledgeDocument.organization_id == org.id,
                                KnowledgeDocument.display_name == md_file.name,
                            )
                        ).scalar()
                        or 0
                    )
                    next_ver = int(max_ver) + 1
                    rel_source = md_file.relative_to(REPO_ROOT).as_posix()

                    doc = KnowledgeDocument(
                        organization_id=org.id,
                        original_filename=md_file.name,
                        display_name=md_file.name,
                        file_type="md",
                        mime_type="text/markdown",
                        file_size=len(raw_bytes),
                        storage_provider="repo_seed",
                        storage_bucket=None,
                        storage_path=None,
                        source_path=rel_source,
                        checksum=checksum,
                        status="PROCESSING",
                        version=next_ver,
                        is_active_version=(next_ver == 1),
                    )
                    db.add(doc)
                    db.flush()

                    try:
                        parsed = extract_and_chunk(
                            filename=md_file.name,
                            content_bytes=raw_bytes,
                            mime_type="text/markdown",
                            document_version=next_ver,
                        )
                        for ch in parsed["chunks"]:
                            stats["chunk_word_counts"].append(ch.word_count)
                        n_chunks = index_document_bytes(
                            db=db,
                            doc=doc,
                            content_bytes=raw_bytes,
                            embedding_client=client,
                        )
                        stats["embedding_requests"] += 1
                        stats["documents_indexed"] += 1
                        stats["total_chunks"] += n_chunks
                        ws_stats["indexed"] += 1
                        ws_stats["chunks"] += n_chunks
                    except Exception as exc:
                        db.rollback()
                        stats["documents_failed"] += 1
                        ws_stats["failed"] += 1
                        print(
                            f"[FAILED] {slug}/{md_file.name}: {type(exc).__name__}",
                            file=sys.stderr,
                        )

                stats["workspaces"][slug] = ws_stats
    finally:
        client.close()

    wcs = stats.pop("chunk_word_counts")
    if wcs:
        stats["chunk_words_min"] = min(wcs)
        stats["chunk_words_avg"] = round(sum(wcs) / len(wcs), 1)
        stats["chunk_words_max"] = max(wcs)
    return stats


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest CommerceOps AI workspace policy documents.")
    parser.add_argument("--all-workspaces", action="store_true", help="Ingest all 3 demo workspaces.")
    args = parser.parse_args()
    if not args.all_workspaces:
        parser.error("Specify --all-workspaces")
    result = ingest_all_workspaces()
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
