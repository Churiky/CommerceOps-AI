"""Preprocessing, domain filtering, weak labeling, pilot annotation export, and group split for Classification."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from ai.classification.labeling import apply_weak_labeling
from ai.classification.text_utils import (
    find_near_duplicates,
    mask_pii,
    normalize_display_text,
    normalize_for_dedup,
)

RANDOM_STATE = 42
ECOM_DOMAIN_KEYWORDS = (
    "đơn hàng", "mã đơn", "giao hàng", "vận chuyển", "ship", "đổi trả", "hoàn tiền",
    "hủy đơn", "huỷ đơn", "thanh toán", "chuyển khoản", "cod", "bảo hành",
    "hàng lỗi", "bị lỗi", "hư hỏng", "sản phẩm", "còn hàng", "size", "giá", "khiếu nại",
)


def run_classification_preprocessing(
    chat_json: Path = Path("data/raw/hf_ecommerce_chat/vi_chatalpaca_cleaned.json"),
    qa_train_parquet: Path = Path("data/raw/hf_support_qa/train-00000-of-00001.parquet"),
    out_dir: Path = Path("data/processed/classification"),
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates: list[dict] = []

    # 1. Extract human opening messages from E-commerce Chat (preserve conversation_id)
    if chat_json.exists():
        with open(chat_json, "r", encoding="utf-8") as f:
            chats = json.load(f)
        for c in chats:
            cid = f"chat_{c.get('id', '')}"
            h_turns = [t.get("value", "") for t in c.get("conversations", []) if t.get("from") == "human"]
            if not h_turns:
                continue
            text = mask_pii(normalize_display_text(h_turns[0]))
            if any(k in text.lower() for k in ECOM_DOMAIN_KEYWORDS):
                candidates.append(
                    {
                        "source_dataset": "5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat",
                        "source_record_id": str(c.get("id", "")),
                        "conversation_id": cid,
                        "text": text,
                    }
                )

    # 2. Extract e-commerce relevant questions from Support QA train split ONLY (never touch raw test!)
    if qa_train_parquet.exists():
        qa_df = pd.read_parquet(qa_train_parquet)
        for idx, row in qa_df.iterrows():
            text = mask_pii(normalize_display_text(str(row["question"])))
            if any(k in text.lower() for k in ("đơn hàng", "giao hàng", "vận chuyển", "đổi trả", "hoàn tiền", "bảo hành", "hủy đơn")):
                candidates.append(
                    {
                        "source_dataset": "ura-hcmut/Vietnamese-Customer-Support-QA",
                        "source_record_id": f"train_{idx}",
                        "conversation_id": f"qa_train_{idx}",
                        "text": text,
                    }
                )

    df = pd.DataFrame(candidates)
    raw_domain_count = len(df)
    df["text_norm"] = df["text"].map(normalize_for_dedup)
    df = df[df["text_norm"] != ""].drop_duplicates(subset=["text_norm"], keep="first").reset_index(drop=True)
    dedup_count = len(df)

    near_dup_report = find_near_duplicates(df["text"].tolist(), threshold=0.88, max_samples=2000)

    # 3. Apply weak labeling
    weak_results = df["text"].map(apply_weak_labeling)
    df["predicted_label"] = [r.predicted_label for r in weak_results]
    df["labeling_confidence"] = [r.confidence for r in weak_results]
    df["is_conflict"] = [r.is_conflict for r in weak_results]
    df["labeling_method"] = "rule_pattern_matching"
    df["labeling_rule_version"] = [r.rule_version for r in weak_results]
    df["is_weak_label"] = True

    # 4. Export Pilot Human Annotation CSV (350-450 candidates, human_label blank)
    workspaces = ["TechGear VN", "Aura Fashion", "GlowSkin Cosmetics"]
    pilot_parts = []
    for lbl, grp in df.groupby("predicted_label"):
        pilot_parts.append(grp.head(50))
    pilot_df = pd.concat(pilot_parts, ignore_index=True).head(450)
    pilot_export = pd.DataFrame(
        {
            "sample_id": [f"CLS_PILOT_{i+1:04d}" for i in range(len(pilot_df))],
            "text": pilot_df["text"],
            "source_dataset": pilot_df["source_dataset"],
            "source_record_id": pilot_df["source_record_id"],
            "workspace_context": [workspaces[i % 3] for i in range(len(pilot_df))],
            "weak_label": pilot_df["predicted_label"],
            "is_weak_label": True,
            "human_label": "",
            "annotator_id": "",
            "annotation_status": "PENDING_ANNOTATION",
            "review_status": "PENDING",
            "notes": "",
        }
    )
    pilot_export.to_csv(out_dir / "pilot_annotation.csv", index=False, encoding="utf-8-sig")

    # 5. Filter to usable weak-labeled classes (>= 5 samples) for exploratory GroupShuffleSplit
    usable = df[df["predicted_label"] != "NEEDS_REVIEW"].copy()
    vc = usable["predicted_label"].value_counts()
    valid_classes = set(vc[vc >= 5].index)
    usable = usable[usable["predicted_label"].isin(valid_classes)].reset_index(drop=True)

    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=RANDOM_STATE)
    train_idx, temp_idx = next(gss1.split(usable, usable["predicted_label"], groups=usable["conversation_id"]))
    train_df = usable.iloc[train_idx].reset_index(drop=True)
    temp_df = usable.iloc[temp_idx].reset_index(drop=True)

    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=RANDOM_STATE)
    val_idx, test_idx = next(gss2.split(temp_df, temp_df["predicted_label"], groups=temp_df["conversation_id"]))
    val_df = temp_df.iloc[val_idx].reset_index(drop=True)
    test_df = temp_df.iloc[test_idx].reset_index(drop=True)

    train_df.to_parquet(out_dir / "train.parquet", index=False)
    val_df.to_parquet(out_dir / "val.parquet", index=False)
    test_df.to_parquet(out_dir / "test.parquet", index=False)

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "preprocessing_version": "classification_prep_v1.0",
        "random_state": RANDOM_STATE,
        "gold_annotations_present": False,
        "domain_filtered_candidates": raw_domain_count,
        "dedup_candidates": dedup_count,
        "weak_label_distribution_all": df["predicted_label"].value_counts().to_dict(),
        "usable_weak_label_count": len(usable),
        "pilot_annotation_count": len(pilot_export),
        "near_duplicate_analysis": near_dup_report,
        "splits": {
            "train": {"count": len(train_df), "labels": train_df["predicted_label"].value_counts().to_dict()},
            "val": {"count": len(val_df), "labels": val_df["predicted_label"].value_counts().to_dict()},
            "test": {"count": len(test_df), "labels": test_df["predicted_label"].value_counts().to_dict()},
        },
    }
    with open(out_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed/classification"))
    args = parser.parse_args()
    res = run_classification_preprocessing(out_dir=args.out_dir)
    print(json.dumps(res["splits"], indent=2))
