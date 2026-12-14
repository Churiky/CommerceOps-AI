"""Preprocessing, PII removal, deduplication, near-duplicate analysis, and stratified split for Sentiment."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sklearn.model_selection import StratifiedShuffleSplit

from ai.classification.text_utils import (
    find_near_duplicates,
    mask_pii,
    normalize_display_text,
    normalize_for_dedup,
)

RANDOM_STATE = 42
LABEL_MAP = {
    "Trung lập": "NEUTRAL",
    "neutral": "NEUTRAL",
    "Tích cực": "POSITIVE",
    "positive": "POSITIVE",
    "Tiêu cực": "NEGATIVE",
    "negative": "NEGATIVE",
}


def run_sentiment_preprocessing(
    raw_csv: Path = Path("data/raw/hf_sentiment/vietnamese-comment-sentiment.csv"),
    chat_json: Path = Path("data/raw/hf_ecommerce_chat/vi_chatalpaca_cleaned.json"),
    out_dir: Path = Path("data/processed/sentiment"),
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(raw_csv, encoding="utf-8-sig")
    raw_count = len(df)

    # Keep only non-PII fields; explicitly drop Author, URL, Source, Channel
    df["label"] = df["Sentiment"].map(LABEL_MAP)
    df["raw_text"] = df["Content"].fillna(df["Title"]).fillna("")
    df["text"] = df["raw_text"].map(mask_pii)
    df["text_norm"] = df["text"].map(normalize_for_dedup)
    df["source_dataset"] = "minhtoan/vietnamese-comment-sentiment"
    df["source_record_id"] = df["ID"].astype(str)

    df = df[df["label"].notna() & (df["text_norm"] != "")].copy()
    non_empty_count = len(df)

    # Detect conflicting labels for identical text_norm
    label_nunique = df.groupby("text_norm")["label"].nunique()
    conflicting_norms = set(label_nunique[label_nunique > 1].index)
    conflict_rows = int(df["text_norm"].isin(conflicting_norms).sum())
    df = df[~df["text_norm"].isin(conflicting_norms)].copy()

    # Exact deduplication on text_norm
    df = df.drop_duplicates(subset=["text_norm"], keep="first").reset_index(drop=True)
    dedup_count = len(df)

    near_dup_report = find_near_duplicates(df["text"].tolist(), threshold=0.88, max_samples=4000)

    keep_cols = ["source_record_id", "source_dataset", "text", "text_norm", "label"]
    df_clean = df[keep_cols].copy()

    # Stratified split 70 / 15 / 15
    sss1 = StratifiedShuffleSplit(n_splits=1, test_size=0.30, random_state=RANDOM_STATE)
    train_idx, temp_idx = next(sss1.split(df_clean, df_clean["label"]))
    train_df = df_clean.iloc[train_idx].reset_index(drop=True)
    temp_df = df_clean.iloc[temp_idx].reset_index(drop=True)

    sss2 = StratifiedShuffleSplit(n_splits=1, test_size=0.50, random_state=RANDOM_STATE)
    val_idx, test_idx = next(sss2.split(temp_df, temp_df["label"]))
    val_df = temp_df.iloc[val_idx].reset_index(drop=True)
    test_df = temp_df.iloc[test_idx].reset_index(drop=True)

    train_df.to_parquet(out_dir / "train.parquet", index=False)
    val_df.to_parquet(out_dir / "val.parquet", index=False)
    test_df.to_parquet(out_dir / "test.parquet", index=False)

    # Generate domain-specific CSKH pilot annotation CSV (PENDING_ANNOTATION)
    if chat_json.exists():
        with open(chat_json, "r", encoding="utf-8") as f:
            chats = json.load(f)
        kws = ("đơn hàng", "giao hàng", "đổi trả", "hoàn tiền", "bị lỗi", "khiếu nại", "thất vọng", "sản phẩm")
        pilot_rows = []
        workspaces = ["TechGear VN", "Aura Fashion", "GlowSkin Cosmetics"]
        for c in chats:
            h_turns = [t.get("value", "") for t in c.get("conversations", []) if t.get("from") == "human"]
            if not h_turns:
                continue
            first = normalize_display_text(h_turns[0])
            if any(k in first.lower() for k in kws):
                pilot_rows.append(
                    {
                        "sample_id": f"SENT_PILOT_{len(pilot_rows)+1:04d}",
                        "text": mask_pii(first),
                        "workspace": workspaces[len(pilot_rows) % 3],
                        "source_dataset": "5CD-AI/Vietnamese-Ecommerce-Multi-turn-Chat",
                        "source_record_id": str(c.get("id", "")),
                        "original_label": "",
                        "human_label": "",
                        "annotator_id": "",
                        "annotation_status": "PENDING_ANNOTATION",
                        "notes": "",
                    }
                )
            if len(pilot_rows) >= 150:
                break
        pd.DataFrame(pilot_rows).to_csv(out_dir / "domain_pilot_annotation.csv", index=False, encoding="utf-8-sig")

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "preprocessing_version": "sentiment_prep_v1.0",
        "random_state": RANDOM_STATE,
        "raw_records": raw_count,
        "non_empty_valid_label_records": non_empty_count,
        "conflicting_label_rows_removed": conflict_rows,
        "dedup_records": dedup_count,
        "pii_columns_removed": ["Author", "URL", "Source", "Channel"],
        "near_duplicate_analysis": near_dup_report,
        "splits": {
            "train": {"count": len(train_df), "labels": train_df["label"].value_counts().to_dict()},
            "val": {"count": len(val_df), "labels": val_df["label"].value_counts().to_dict()},
            "test": {"count": len(test_df), "labels": test_df["label"].value_counts().to_dict()},
        },
    }
    with open(out_dir / "manifest.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", type=Path, default=Path("data/processed/sentiment"))
    args = parser.parse_args()
    res = run_sentiment_preprocessing(out_dir=args.out_dir)
    print(json.dumps(res["splits"], indent=2))
