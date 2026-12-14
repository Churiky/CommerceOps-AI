from pathlib import Path
from unittest.mock import patch

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from ai.classification.labeling import apply_weak_labeling
from ai.classification.predict import ClassificationModelNotReadyError, TicketClassifierPredictor
from ai.classification.text_utils import mask_pii, normalize_display_text, normalize_for_dedup
from ai.evaluation.metrics import evaluate_classifier
from ai.sentiment.predict import SentimentModelNotReadyError, SentimentPredictor


def test_text_normalization_pii_and_weak_labeling():
    raw = "  Chào shop,   email tôi là test@example.com SĐT 0901234567 xem https://fb.com/123  "
    masked = mask_pii(raw)
    assert "[EMAIL]" in masked
    assert "[PHONE]" in masked
    assert "[URL]" in masked
    assert "test@example.com" not in masked

    assert normalize_display_text("Hòa   bình") == "Hòa bình"
    assert normalize_for_dedup("Đơn hàng, ở đâu?!") == "đơn hàng ở đâu"

    res_ship = apply_weak_labeling("Đơn này giao hàng chậm quá chưa nhận được hàng")
    assert res_ship.predicted_label == "SHIPPING"
    assert res_ship.is_conflict is False

    res_conflict = apply_weak_labeling("Tôi muốn hủy đơn và yêu cầu hoàn tiền ngay")
    assert res_conflict.predicted_label == "NEEDS_REVIEW"
    assert res_conflict.is_conflict is True


def test_evaluation_metrics_and_artifact_persistence(tmp_path: Path):
    metrics = evaluate_classifier(["POSITIVE", "NEGATIVE"], ["POSITIVE", "POSITIVE"], ["POSITIVE", "NEGATIVE"])
    assert metrics["accuracy"] == 0.5
    assert metrics["macro_f1"] < 0.5

    # Missing artifact raises ModelNotReadyError
    try:
        SentimentPredictor(tmp_path / "missing")
        assert False, "Expected SentimentModelNotReadyError"
    except SentimentModelNotReadyError:
        pass

    try:
        TicketClassifierPredictor(tmp_path / "missing")
        assert False, "Expected ClassificationModelNotReadyError"
    except ClassificationModelNotReadyError:
        pass

    # Save & load minimal sentiment pipeline
    pipe = Pipeline([("tfidf", TfidfVectorizer()), ("clf", LogisticRegression(random_state=42))])
    pipe.fit(["tốt quá", "tệ quá", "bình thường"], ["POSITIVE", "NEGATIVE", "NEUTRAL"])
    s_dir = tmp_path / "sentiment"
    s_dir.mkdir()
    joblib.dump(pipe, s_dir / "model.joblib")
    (s_dir / "metadata.json").write_text(
        '{"model_name":"sentiment_analyzer","model_version":"1.0.0","selected_model":"tfidf_logistic_regression"}',
        encoding="utf-8",
    )
    pred = SentimentPredictor(s_dir).predict("sản phẩm tốt quá")
    assert pred["predicted_label"] in {"POSITIVE", "NEUTRAL", "NEGATIVE"}


def _setup_ticket(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "ml_owner@techgear.vn", "password": "Password123", "full_name": "ML Owner"},
    )
    tok_a = client.post(
        "/api/v1/auth/login",
        json={"email": "ml_owner@techgear.vn", "password": "Password123"},
    ).json()["access_token"]
    h_a = {"Authorization": f"Bearer {tok_a}"}

    client.post(
        "/api/v1/auth/register",
        json={"email": "ml_other@aura.vn", "password": "Password123", "full_name": "Other"},
    )
    tok_b = client.post(
        "/api/v1/auth/login",
        json={"email": "ml_other@aura.vn", "password": "Password123"},
    ).json()["access_token"]
    h_b = {"Authorization": f"Bearer {tok_b}"}

    ws_id = client.post(
        "/api/v1/workspaces",
        json={"name": "TechGear VN", "slug": "techgear-ml", "business_type": "Electronics"},
        headers=h_a,
    ).json()["id"]
    cust_id = client.post(
        f"/api/v1/workspaces/{ws_id}/customers",
        json={"full_name": "Khach ML"},
        headers=h_a,
    ).json()["id"]
    ticket_id = client.post(
        f"/api/v1/workspaces/{ws_id}/tickets",
        json={
            "customer_id": cust_id,
            "subject": "Chưa nhận được hàng",
            "description": "Đơn giao hàng 5 ngày chưa tới.",
            "priority": "HIGH",
        },
        headers=h_a,
    ).json()["id"]
    return ws_id, ticket_id, h_a, h_b


def test_ai_endpoints_manual_lock_tenant_isolation_and_unavailable(client, tmp_path):
    ws_id, ticket_id, h_a, h_b = _setup_ticket(client)

    # 1. Model unavailable -> 503
    with patch("app.services.ai_inference_service.get_classifier_predictor", side_effect=ClassificationModelNotReadyError("missing")):
        res_503 = client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/classify", headers=h_a)
        assert res_503.status_code == 503

    # 2. Mock predictors -> classify + sentiment + manual review lock
    class _FakeCls:
        def predict(self, _text):
            return {
                "predicted_label": "SHIPPING",
                "model_name": "ticket_classifier",
                "model_version": "1.0.0-experimental-weak",
                "prediction_method": "tfidf_logistic_regression",
                "requires_review": False,
                "is_experimental": True,
            }

    class _FakeSent:
        def predict(self, _text):
            return {
                "predicted_label": "NEGATIVE",
                "model_name": "sentiment_analyzer",
                "model_version": "1.0.0",
                "prediction_method": "tfidf_linear_svc",
                "requires_review": False,
            }

    with (
        patch("app.services.ai_inference_service.get_classifier_predictor", return_value=_FakeCls()),
        patch("app.services.ai_inference_service.get_sentiment_predictor", return_value=_FakeSent()),
    ):
        an_res = client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/analyze", headers=h_a)
        assert an_res.status_code == 200
        assert an_res.json()["classification"]["predicted_label"] == "SHIPPING"
        assert an_res.json()["sentiment"]["predicted_label"] == "NEGATIVE"

        # Manual correction -> sets ORDER_STATUS and locks against auto-overwrite
        rev_res = client.patch(
            f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/ai-review",
            json={"category": "ORDER_STATUS"},
            headers=h_a,
        )
        assert rev_res.status_code == 200
        assert rev_res.json()[0]["manual_reviewed"] is True

        # Re-running classify records history but skips overwriting ticket.category
        re_cls = client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/classify", headers=h_a)
        assert re_cls.status_code == 200
        assert re_cls.json()["prediction_metadata"]["skipped_ticket_overwrite"] is True

        t_detail = client.get(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}", headers=h_a).json()
        assert t_detail["category"] == "ORDER_STATUS"

    # Cross-tenant denied
    assert client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/classify", headers=h_b).status_code == 403
    assert client.get(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/predictions", headers=h_b).status_code == 403


def test_live_inference_with_real_joblib_artifacts(client):
    """Smoke test loading real Joblib artifacts through FastAPI HTTP endpoints (no mocks)."""
    from app.services.ai_inference_service import get_classifier_predictor, get_sentiment_predictor

    get_classifier_predictor.cache_clear()
    get_sentiment_predictor.cache_clear()

    ws_id, ticket_id, h_a, _ = _setup_ticket(client)

    cls_res = client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/classify", headers=h_a)
    assert cls_res.status_code == 200
    cls_data = cls_res.json()
    assert cls_data["prediction_type"] == "CLASSIFICATION"
    assert cls_data["model_version"] == "1.0.0-experimental-weak"
    assert cls_data["prediction_metadata"]["is_experimental"] is True

    sent_res = client.post(f"/api/v1/workspaces/{ws_id}/tickets/{ticket_id}/analyze-sentiment", headers=h_a)
    assert sent_res.status_code == 200
    sent_data = sent_res.json()
    assert sent_data["prediction_type"] == "SENTIMENT"
    assert sent_data["model_version"] == "1.0.0"
    assert sent_data["predicted_label"] in {"POSITIVE", "NEUTRAL", "NEGATIVE"}
