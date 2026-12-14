from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"
for p in (str(REPO_ROOT), str(BACKEND_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

load_dotenv(BACKEND_DIR / ".env")

from ai.embeddings.gemini_client import GeminiEmbeddingClient, GeminiGenerationClient  # noqa: E402
from app.core.config import get_settings  # noqa: E402
from app.core.database import get_engine  # noqa: E402
from app.models.knowledge_chunk import KnowledgeChunk  # noqa: E402
from app.models.organization import Organization  # noqa: E402
from app.services.knowledge_service import RAG_SYSTEM_INSTRUCTION, search_knowledge  # noqa: E402


def run_evaluation() -> dict[str, Any]:
    settings = get_settings()
    engine = get_engine()
    if engine is None:
        raise RuntimeError("DATABASE_URL is not configured.")
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    eval_path = REPO_ROOT / "ai" / "rag" / "eval_dataset.json"
    cases = json.loads(eval_path.read_text(encoding="utf-8"))

    emb_client = GeminiEmbeddingClient(
        api_key=settings.gemini_api_key,
        model_id=settings.gemini_embedding_model,
        expected_dimension=settings.gemini_embedding_dimension,
    )
    gen_client = GeminiGenerationClient(
        api_key=settings.gemini_api_key,
        model_id=settings.gemini_generation_model,
    )

    per_ws: dict[str, dict[str, Any]] = {}
    all_sims: list[float] = []
    cross_tenant_results: list[dict[str, Any]] = []
    no_context_results: list[dict[str, Any]] = []
    generation_samples: list[dict[str, Any]] = []

    try:
        with SessionLocal() as db:
            orgs = {
                org.slug: org
                for org in db.execute(select(Organization)).scalars().all()
            }

            for case in cases:
                ws = case["workspace"]
                org = orgs[ws]
                ws_bucket = per_ws.setdefault(
                    ws,
                    {"total": 0, "hit_at_1": 0, "hit_at_3": 0, "hit_at_5": 0, "mrr_sum": 0.0, "top1_sims": []},
                )
                ws_bucket["total"] += 1

                # Search with threshold=0.0 first to inspect raw similarity distribution, and also check configured threshold
                res = search_knowledge(
                    db=db,
                    organization_id=org.id,
                    query=case["query"],
                    top_k=5,
                    similarity_threshold=0.0,
                    embedding_client=emb_client,
                )
                filenames = [h.filename for h in res.hits]
                if res.hits:
                    ws_bucket["top1_sims"].append(res.hits[0].similarity_score)
                    all_sims.append(res.hits[0].similarity_score)

                expected = case["expected_document"]
                rank = next((i + 1 for i, fn in enumerate(filenames) if fn == expected), None)
                if rank is not None:
                    if rank <= 1:
                        ws_bucket["hit_at_1"] += 1
                    if rank <= 3:
                        ws_bucket["hit_at_3"] += 1
                    if rank <= 5:
                        ws_bucket["hit_at_5"] += 1
                    ws_bucket["mrr_sum"] += 1.0 / rank

            # Cross-tenant isolation check (6 pairs): ensure hits NEVER contain doc from other workspaces
            slugs = ["techgear-vn", "aura-fashion", "glowskin-cosmetics"]
            sample_queries = {
                "techgear-vn": "Bảo hành bàn phím cơ và trả góp 0%",
                "aura-fashion": "Đổi size áo trong 14 ngày",
                "glowskin-cosmetics": "Cách dùng Vitamin C và Retinol",
            }
            for target_ws in slugs:
                target_org = orgs[target_ws]
                for foreign_ws in slugs:
                    if foreign_ws == target_ws:
                        continue
                    res = search_knowledge(
                        db=db,
                        organization_id=target_org.id,
                        query=sample_queries[foreign_ws],
                        top_k=5,
                        similarity_threshold=0.0,
                        embedding_client=emb_client,
                    )
                    # Verify every returned chunk belongs strictly to target_org.id in DB
                    leaked = False
                    for h in res.hits:
                        chunk_org = db.execute(
                            select(KnowledgeChunk.organization_id).where(KnowledgeChunk.id == h.chunk_id)
                        ).scalar_one()
                        if chunk_org != target_org.id:
                            leaked = True
                    cross_tenant_results.append(
                        {
                            "target_workspace": target_ws,
                            "foreign_query_from": foreign_ws,
                            "hits_returned": len(res.hits),
                            "cross_tenant_leak": leaked,
                        }
                    )

            # No-context handling check with configured threshold
            oos_queries = [
                ("techgear-vn", "Hướng dẫn công thức nấu phở bò Hà Nội truyền thống"),
                ("aura-fashion", "Giá cổ phiếu ngân hàng hôm nay tăng hay giảm"),
                ("glowskin-cosmetics", "Chính sách tuyển dụng thực tập sinh kế toán năm 2027"),
            ]
            for ws, q in oos_queries:
                res = search_knowledge(
                    db=db,
                    organization_id=orgs[ws].id,
                    query=q,
                    top_k=5,
                    similarity_threshold=settings.rag_similarity_threshold,
                    embedding_client=emb_client,
                )
                no_context_results.append(
                    {
                        "workspace": ws,
                        "query": q,
                        "status": res.status,
                        "hits_count": len(res.hits),
                    }
                )

            # Live Generation & Citation verification (1 per workspace)
            for ws in slugs:
                case = next(c for c in cases if c["workspace"] == ws)
                org = orgs[ws]
                res = search_knowledge(
                    db=db,
                    organization_id=org.id,
                    query=case["query"],
                    top_k=3,
                    similarity_threshold=settings.rag_similarity_threshold,
                    embedding_client=emb_client,
                )
                if res.hits:
                    ctx = "\n\n".join(f"[{h.filename} | {h.heading}]\n{h.content}" for h in res.hits)
                    prompt = (
                        f"<ticket_context>Câu hỏi khách hàng: {case['query']}</ticket_context>\n"
                        f"<order_context>Không có đơn hàng đính kèm.</order_context>\n"
                        f"<retrieved_policy_data>\n{ctx}\n</retrieved_policy_data>"
                    )
                    answer = gen_client.generate_text(RAG_SYSTEM_INSTRUCTION, prompt)
                    generation_samples.append(
                        {
                            "workspace": ws,
                            "query": case["query"],
                            "top_citation": res.hits[0].filename,
                            "top_score": res.hits[0].similarity_score,
                            "answer_preview": answer[:300],
                            "citations_verified_in_org": all(
                                db.execute(
                                    select(KnowledgeChunk.organization_id).where(KnowledgeChunk.id == h.chunk_id)
                                ).scalar_one()
                                == org.id
                                for h in res.hits
                            ),
                        }
                    )
    finally:
        emb_client.close()
        gen_client.close()

    summary_ws: dict[str, Any] = {}
    tot_n = tot_r1 = tot_r3 = tot_r5 = 0
    tot_mrr = 0.0
    for ws, b in per_ws.items():
        n = b["total"]
        tot_n += n
        tot_r1 += b["hit_at_1"]
        tot_r3 += b["hit_at_3"]
        tot_r5 += b["hit_at_5"]
        tot_mrr += b["mrr_sum"]
        summary_ws[ws] = {
            "queries": n,
            "recall_at_1": round(b["hit_at_1"] / n, 4),
            "recall_at_3": round(b["hit_at_3"] / n, 4),
            "recall_at_5": round(b["hit_at_5"] / n, 4),
            "mrr": round(b["mrr_sum"] / n, 4),
            "top1_sim_min": round(min(b["top1_sims"]), 4) if b["top1_sims"] else None,
            "top1_sim_avg": round(sum(b["top1_sims"]) / len(b["top1_sims"]), 4) if b["top1_sims"] else None,
        }

    report = {
        "overall": {
            "queries": tot_n,
            "recall_at_1": round(tot_r1 / tot_n, 4),
            "recall_at_3": round(tot_r3 / tot_n, 4),
            "recall_at_5": round(tot_r5 / tot_n, 4),
            "mrr": round(tot_mrr / tot_n, 4),
            "top1_sim_min": round(min(all_sims), 4) if all_sims else None,
            "top1_sim_avg": round(sum(all_sims) / len(all_sims), 4) if all_sims else None,
            "configured_threshold": settings.rag_similarity_threshold,
        },
        "by_workspace": summary_ws,
        "cross_tenant_isolation": cross_tenant_results,
        "no_context_handling": no_context_results,
        "live_generation_samples": generation_samples,
    }
    return report


if __name__ == "__main__":
    print(json.dumps(run_evaluation(), ensure_ascii=False, indent=2))
