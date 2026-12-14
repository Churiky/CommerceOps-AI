import math
from uuid import uuid4

import httpx
import pytest

from ai.embeddings.gemini_client import (
    EmbeddingDimensionError,
    GeminiApiError,
    GeminiConfigError,
    GeminiEmbeddingClient,
    GeminiGenerationClient,
)
from ai.rag.ingestion import DocumentValidationError, extract_and_chunk, validate_document_file
from app.services import knowledge_service


def _fake_vec(seed: float, dim: int = 3072) -> list[float]:
    v = [0.0] * dim
    v[0] = seed
    v[1] = math.sqrt(max(0.0, 1.0 - seed * seed))
    return v


class _FakeEmbedClient:
    model_id = "gemini-embedding-001"

    def __init__(self, query_seed: float = 0.99, doc_seed: float = 0.99) -> None:
        self.query_seed = query_seed
        self.doc_seed = doc_seed
        self.doc_calls = 0

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self.doc_calls += 1
        return [_fake_vec(self.doc_seed) for _ in texts]

    def embed_query(self, text: str) -> list[float]:
        return _fake_vec(self.query_seed)


class _FakeGenClient:
    model_id = "gemini-2.5-flash"

    def __init__(self) -> None:
        self.last_prompt: str = ""

    def generate_text(self, system_instruction: str, user_prompt: str) -> str:
        self.last_prompt = user_prompt
        return "Dạ, cửa hàng hỗ trợ đổi size trong vòng 14 ngày kể từ ngày nhận hàng."


def _register_and_create_ws(client, email: str, ws_name: str, slug: str):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": ws_name},
    )
    assert reg.status_code == 201
    login = client.post("/api/v1/auth/login", json={"email": email, "password": "Password123!"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    ws = client.post(
        "/api/v1/workspaces",
        json={"name": ws_name, "slug": slug, "business_type": "Retail"},
        headers=headers,
    )
    assert ws.status_code == 201
    return headers, ws.json()["id"]


def test_document_validation_and_chunking():
    with pytest.raises(DocumentValidationError):
        validate_document_file("empty.md", b"   ")
    with pytest.raises(DocumentValidationError):
        validate_document_file("malware.exe", b"abc")
    with pytest.raises(DocumentValidationError):
        validate_document_file("big.txt", b"x" * (11 * 1024 * 1024))

    md = (
        "# Chính sách giao hàng\n\n"
        "Thời gian giao hàng nội thành Hà Nội và TP.HCM từ 1 đến 2 ngày làm việc.\n\n"
        "## Phí vận chuyển\n\nMiễn phí cho đơn từ 500.000đ."
    ).encode("utf-8")
    parsed = extract_and_chunk("../../policy.md", md, "text/markdown")
    assert parsed["safe_filename"] == "policy.md"
    assert len(parsed["chunks"]) >= 1
    assert "Chính sách giao hàng" in (parsed["chunks"][0].heading or "")


def test_gemini_client_error_handling(monkeypatch):
    def _mock_401(self, url, params=None, json=None):
        return httpx.Response(401, json={"error": "unauthorized"})

    monkeypatch.setattr(httpx.Client, "post", _mock_401)
    c = GeminiEmbeddingClient(api_key="bad", expected_dimension=3072, max_retries=0)
    with pytest.raises(GeminiConfigError):
        c.embed_query("test")
    c.close()

    def _mock_bad_dim(self, url, params=None, json=None):
        return httpx.Response(200, json={"embedding": {"values": [0.1, 0.2, 0.3]}})

    monkeypatch.setattr(httpx.Client, "post", _mock_bad_dim)
    c2 = GeminiEmbeddingClient(api_key="ok", expected_dimension=3072, max_retries=0)
    with pytest.raises(EmbeddingDimensionError):
        c2.embed_query("test")
    c2.close()

    attempts = {"n": 0}

    def _mock_retry_then_ok(self, url, params=None, json=None):
        attempts["n"] += 1
        if attempts["n"] == 1:
            return httpx.Response(429, json={"error": "rate limit"})
        return httpx.Response(200, json={"embedding": {"values": _fake_vec(0.5)}})

    monkeypatch.setattr(httpx.Client, "post", _mock_retry_then_ok)
    c3 = GeminiEmbeddingClient(api_key="ok", expected_dimension=3072, max_retries=1)
    vec = c3.embed_query("test")
    assert len(vec) == 3072
    assert attempts["n"] == 2
    c3.close()

    def _mock_timeout(self, url, params=None, json=None):
        raise httpx.TimeoutException("timed out")

    monkeypatch.setattr(httpx.Client, "post", _mock_timeout)
    c4 = GeminiEmbeddingClient(api_key="ok", expected_dimension=3072, max_retries=0)
    with pytest.raises(GeminiApiError):
        c4.embed_query("test")
    c4.close()


def test_upload_dedup_versioning_search_rag_and_tenant_isolation(client, monkeypatch, tmp_path):
    monkeypatch.setenv("STORAGE_LOCAL_DIR", str(tmp_path / "uploads"))
    from app.core.config import get_settings

    get_settings.cache_clear()

    fake_emb = _FakeEmbedClient(query_seed=0.99, doc_seed=0.99)
    fake_gen = _FakeGenClient()
    monkeypatch.setattr(knowledge_service, "get_embedding_client", lambda: fake_emb)
    monkeypatch.setattr(knowledge_service, "get_generation_client", lambda: fake_gen)

    headers_a, ws_a = _register_and_create_ws(client, "owner_a@example.com", "Shop A", "shop-a-rag")
    headers_b, ws_b = _register_and_create_ws(client, "owner_b@example.com", "Shop B", "shop-b-rag")

    # 1. Upload v1 synchronously
    policy_v1 = "# Chính sách đổi size\n\nHỗ trợ đổi size trong 14 ngày.".encode("utf-8")
    r1 = client.post(
        f"/api/v1/workspaces/{ws_a}/knowledge/documents?sync=true",
        files={"file": ("return-policy.md", policy_v1, "text/markdown")},
        headers=headers_a,
    )
    assert r1.status_code == 201
    doc_v1 = r1.json()["document"]
    assert doc_v1["status"] == "INDEXED"
    assert doc_v1["version"] == 1
    assert fake_emb.doc_calls == 1

    # 2. Idempotent re-upload of identical file skips embedding
    r_dup = client.post(
        f"/api/v1/workspaces/{ws_a}/knowledge/documents?sync=true",
        files={"file": ("return-policy.md", policy_v1, "text/markdown")},
        headers=headers_a,
    )
    assert r_dup.status_code == 201
    assert r_dup.json()["deduplicated"] is True
    assert fake_emb.doc_calls == 1

    # 3. Upload modified content creates v2 and supersedes v1
    policy_v2 = "# Chính sách đổi size\n\nHỗ trợ đổi size trong 14 ngày, miễn phí ship 1 chiều.".encode("utf-8")
    r2 = client.post(
        f"/api/v1/workspaces/{ws_a}/knowledge/documents?sync=true",
        files={"file": ("return-policy.md", policy_v2, "text/markdown")},
        headers=headers_a,
    )
    assert r2.status_code == 201
    assert r2.json()["document"]["version"] == 2
    assert r2.json()["document"]["is_active_version"] is True

    # 4. Tenant isolation: Workspace B cannot search or view Workspace A documents
    r_cross_doc = client.get(
        f"/api/v1/workspaces/{ws_b}/knowledge/documents/{doc_v1['id']}",
        headers=headers_b,
    )
    assert r_cross_doc.status_code == 404

    r_search_b = client.post(
        f"/api/v1/workspaces/{ws_b}/knowledge/search",
        json={"query": "đổi size", "top_k": 5},
        headers=headers_b,
    )
    assert r_search_b.status_code == 200
    assert r_search_b.json()["status"] == "NO_RELEVANT_CONTEXT"
    assert r_search_b.json()["hits"] == []

    # 5. Workspace A semantic search hits v2
    r_search_a = client.post(
        f"/api/v1/workspaces/{ws_a}/knowledge/search",
        json={"query": "đổi size", "top_k": 5},
        headers=headers_a,
    )
    assert r_search_a.status_code == 200
    assert r_search_a.json()["status"] == "OK"
    assert len(r_search_a.json()["hits"]) == 1
    assert r_search_a.json()["hits"][0]["document_version"] == 2

    # 6. Ticket RAG suggest-reply + internal note protection + human review
    cust = client.post(
        f"/api/v1/workspaces/{ws_a}/customers",
        json={"full_name": "Nguyễn Văn A", "email": "khach@example.com"},
        headers=headers_a,
    ).json()
    ticket = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets",
        json={"customer_id": cust["id"], "subject": "Hỏi đổi size áo", "description": "Áo hơi chật"},
        headers=headers_a,
    ).json()

    # Add an internal note that MUST NOT leak to Gemini prompt
    client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket['id']}/messages",
        json={"sender_type": "AGENT", "content": "SECRET_INTERNAL_NOTE_DO_NOT_SEND", "is_internal": True},
        headers=headers_a,
    )

    r_sug = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket['id']}/suggest-reply",
        json={},
        headers=headers_a,
    )
    assert r_sug.status_code == 200
    sug = r_sug.json()
    assert sug["status"] == "GENERATED"
    assert len(sug["citations"]) == 1
    assert sug["citations"][0]["filename"] == "return-policy.md"
    assert "SECRET_INTERNAL_NOTE_DO_NOT_SEND" not in fake_gen.last_prompt

    # Review: EDIT
    r_rev = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket['id']}/ai-suggestions/{sug['id']}/review",
        json={"action": "EDIT", "edited_content": "Chào anh A, shop hỗ trợ đổi size trong 14 ngày ạ."},
        headers=headers_a,
    )
    assert r_rev.status_code == 200
    assert r_rev.json()["status"] == "EDITED"
    assert "14 ngày" in r_rev.json()["final_content"]

    # 7. No-context handling when similarity < threshold
    fake_emb.query_seed = 0.0
    r_noc = client.post(
        f"/api/v1/workspaces/{ws_a}/tickets/{ticket['id']}/suggest-reply",
        json={"custom_query": "câu hỏi không liên quan"},
        headers=headers_a,
    )
    assert r_noc.status_code == 200
    assert r_noc.json()["status"] == "NO_RELEVANT_CONTEXT"
    assert r_noc.json()["citations"] == []
