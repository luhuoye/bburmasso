# -*- coding: utf-8 -*-
"""
能力测试模块：计算准确率与 CER
"""

import os
from typing import List, Tuple, Dict, Optional, Callable
from pathlib import Path


def edit_distance(s1: str, s2: str) -> int:
    """Levenshtein 编辑距离"""
    if len(s1) < len(s2):
        return edit_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = range(len(s2) + 1)
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def cer(pred: str, gt: str) -> float:
    """Character Error Rate"""
    if not gt:
        return 0.0 if not pred else 1.0
    return edit_distance(pred, gt) / len(gt)


def evaluate_from_label(
    label_file: str,
    images_root: str,
    ocr_wrapper,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> Dict:
    """
    使用 label.txt 进行能力测试
    label 格式: images/xxx.jpg\t真实文本
    """
    results = []
    total_cer = 0.0
    exact_match = 0

    with open(label_file, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]

    total = len(lines)
    for i, line in enumerate(lines):
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        rel_path, gt = parts[0], parts[1]
        img_path = os.path.join(images_root, rel_path) if not os.path.isabs(rel_path) else rel_path
        # 兼容 images/ 前缀
        if not os.path.exists(img_path):
            img_path = os.path.join(images_root, os.path.basename(rel_path))

        if not os.path.exists(img_path):
            continue

        preds = ocr_wrapper.recognize(img_path)
        pred_text = "".join([t for t, _ in preds]) if preds else ""

        c = cer(pred_text, gt)
        total_cer += c
        is_exact = pred_text == gt
        if is_exact:
            exact_match += 1

        results.append({
            "image": rel_path,
            "gt": gt,
            "pred": pred_text,
            "cer": round(c, 4),
            "exact": is_exact,
        })

        if progress_callback:
            progress_callback(i + 1, total, f"测试中 {i+1}/{total}")

    n = len(results) or 1
    summary = {
        "total": n,
        "exact_match": exact_match,
        "accuracy": round(exact_match / n, 4),
        "avg_cer": round(total_cer / n, 4),
        "details": results,
    }
    return summary
