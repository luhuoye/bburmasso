# -*- coding: utf-8 -*-
"""
PaddleOCR 封装
支持识别、微调准备、评估
"""

import os
from typing import List, Tuple, Optional, Dict, Any
from pathlib import Path


class PaddleOCRWrapper:
    """对 PaddleOCR 的轻量封装，方便在 GUI 中调用"""

    def __init__(
        self,
        lang: str = "ch",  # 后续可扩展自定义字典
        use_gpu: bool = False,
        det: bool = True,
        rec: bool = True,
        show_log: bool = False,
    ):
        self.lang = lang
        self.use_gpu = use_gpu
        self.ocr = None
        self._init_ocr(det=det, rec=rec, show_log=show_log)

    def _init_ocr(self, det: bool = True, rec: bool = True, show_log: bool = False):
        try:
            from paddleocr import PaddleOCR
            self.ocr = PaddleOCR(
                use_angle_cls=True,
                lang=self.lang,
                use_gpu=self.use_gpu,
                show_log=show_log,
                det=det,
                rec=rec,
            )
        except ImportError:
            self.ocr = None
            print("警告: 未安装 paddleocr，识别功能不可用。请执行: pip install paddleocr paddlepaddle")

    def is_available(self) -> bool:
        return self.ocr is not None

    def recognize(self, image_path: str) -> List[Tuple[str, float]]:
        """
        识别单张图片
        返回: [(文本, 置信度), ...]
        """
        if not self.is_available():
            return []

        result = self.ocr.ocr(image_path, cls=True)
        texts = []
        if result and result[0]:
            for line in result[0]:
                if line and len(line) >= 2:
                    text_info = line[1]
                    if isinstance(text_info, (list, tuple)) and len(text_info) >= 2:
                        texts.append((str(text_info[0]), float(text_info[1])))
                    else:
                        texts.append((str(text_info), 1.0))
        return texts

    def recognize_batch(self, image_paths: List[str]) -> List[List[Tuple[str, float]]]:
        return [self.recognize(p) for p in image_paths]


def prepare_rec_dataset(
    label_file: str,
    output_dir: str,
    train_ratio: float = 0.8,
    val_ratio: float = 0.1,
) -> Dict[str, str]:
    """
    将合成的 label.txt 划分为 train/val/test
    返回各子集路径
    """
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    with open(label_file, "r", encoding="utf-8") as f:
        lines = [ln.strip() for ln in f if ln.strip()]

    import random
    random.shuffle(lines)

    n = len(lines)
    n_train = int(n * train_ratio)
    n_val = int(n * val_ratio)

    train_lines = lines[:n_train]
    val_lines = lines[n_train : n_train + n_val]
    test_lines = lines[n_train + n_val :]

    paths = {}
    for name, data in [("train", train_lines), ("val", val_lines), ("test", test_lines)]:
        p = output_dir / f"{name}.txt"
        with open(p, "w", encoding="utf-8") as f:
            f.write("\n".join(data))
        paths[name] = str(p)

    return paths


def build_yi_dict(output_path: str = "data/models/yi_dict.txt") -> str:
    """生成彝文识别字典（供 PaddleOCR 微调使用）"""
    from src.utils.yi_chars import YI_SYLLABLES, PUNCTUATION

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    chars = sorted(set(YI_SYLLABLES + PUNCTUATION))
    with open(output_path, "w", encoding="utf-8") as f:
        for c in chars:
            f.write(c + "\n")
    return output_path
