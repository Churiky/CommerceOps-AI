"""Context-aware weak labeling rules for CommerceOps AI 9 ticket categories.

NOTE: Weak labels are marked is_weak_label=True and MUST NOT be treated as human-verified ground truth.
"""

import re
from dataclasses import dataclass

RULE_VERSION = "weak_rules_v1.0"

CATEGORY_PATTERNS: dict[str, list[re.Pattern[str]]] = {
    "CANCELLATION": [
        re.compile(r"\bh[uủ]y\s*(đơn|hàng|giao dịch|mua)\b", re.IGNORECASE),
        re.compile(r"\bkhông\s*muốn\s*(mua|nhận|lấy)\s*(nữa|đơn)\b", re.IGNORECASE),
    ],
    "RETURN_REFUND": [
        re.compile(r"\b(đổi\s*trả|trả\s*hàng|đổi\s*hàng|đổi\s*size|hoàn\s*tiền|refund)\b", re.IGNORECASE),
        re.compile(r"\bbảo\s*hành\b", re.IGNORECASE),
    ],
    "PRODUCT_DEFECT": [
        re.compile(r"\b(bị\s*lỗi|hàng\s*lỗi|hư\s*hỏng|bị\s*vỡ|bị\s*rách|trầy\s*xước|giao\s*sai|thiếu\s*hàng|không\s*hoạt\s*động|hết\s*hạn)\b", re.IGNORECASE),
    ],
    "ORDER_STATUS": [
        re.compile(r"\b(kiểm\s*tra|xem|tra\s*cứu|tình\s*trạng|trạng\s*thái)\s*(đơn|mã\s*đơn)\b", re.IGNORECASE),
        re.compile(r"\bđơn\s*hàng\s*(của\s*tôi|mình|em)?\s*(đến\s*đâu|ở\s*đâu|thế\s*nào|xong\s*chưa)\b", re.IGNORECASE),
    ],
    "SHIPPING": [
        re.compile(r"\b(giao\s*hàng|vận\s*chuyển|phí\s*ship|shipper|bưu\s*điện|chưa\s*nhận\s*được\s*hàng|giao\s*nhanh)\b", re.IGNORECASE),
    ],
    "PAYMENT": [
        re.compile(r"\b(thanh\s*toán|chuyển\s*khoản|thu\s*hộ|cod|thẻ\s*tín\s*dụng|ví\s*điện\s*tử|hóa\s*đơn\s*vat|trừ\s*tiền)\b", re.IGNORECASE),
    ],
    "COMPLAINT": [
        re.compile(r"\b(khiếu\s*nại|phàn\s*nàn|quá\s*tệ|thất\s*vọng|lừa\s*đảo|thái\s*độ\s*(kém|tệ)|làm\s*ăn\s*kiểu)\b", re.IGNORECASE),
    ],
    "PRODUCT_INQUIRY": [
        re.compile(r"\b(còn\s*hàng|giá\s*bao\s*nhiêu|kích\s*thước|thông\s*số|chất\s*liệu|thành\s*phần|tư\s*vấn\s*sản\s*phẩm|có\s*màu)\b", re.IGNORECASE),
    ],
}


@dataclass
class WeakLabelResult:
    predicted_label: str
    confidence: float
    is_conflict: bool
    matched_categories: list[str]
    rule_version: str = RULE_VERSION


def apply_weak_labeling(text: str) -> WeakLabelResult:
    """Assign candidate weak label or NEEDS_REVIEW on multi-category conflict / no match."""
    matches: list[str] = []
    total_hits = 0
    for category, patterns in CATEGORY_PATTERNS.items():
        hits = sum(1 for p in patterns if p.search(text))
        if hits > 0:
            matches.append(category)
            total_hits += hits

    if len(matches) == 1:
        conf = min(0.6 + 0.15 * total_hits, 0.9)
        return WeakLabelResult(
            predicted_label=matches[0],
            confidence=round(conf, 2),
            is_conflict=False,
            matched_categories=matches,
        )

    if len(matches) > 1:
        return WeakLabelResult(
            predicted_label="NEEDS_REVIEW",
            confidence=0.4,
            is_conflict=True,
            matched_categories=matches,
        )

    return WeakLabelResult(
        predicted_label="NEEDS_REVIEW",
        confidence=0.0,
        is_conflict=False,
        matched_categories=[],
    )
