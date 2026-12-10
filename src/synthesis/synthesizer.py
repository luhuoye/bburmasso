# -*- coding: utf-8 -*-
"""
一键合成凉山彝文图片数据
输出格式兼容 PaddleOCR 训练（图片 + label.txt）
"""

import os
import time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Optional, Callable, List, Tuple
import json

from PIL import Image

from src.synthesis.text_generator import YiTextGenerator
from src.synthesis.renderer import YiRenderer
from src.synthesis.augmenter import ImageAugmenter
from src.utils.performance import get_system_info, recommend_workers


def _worker_synthesize(
    args: Tuple,
) -> Tuple[str, str]:
    """子进程工作函数"""
    (
        idx,
        text,
        out_dir,
        font_path,
        intensity,
        min_size,
        max_size,
    ) = args

    renderer = YiRenderer(font_path)
    augmenter = ImageAugmenter(intensity=intensity)

    img = renderer.render_varied(text, min_size=min_size, max_size=max_size)
    img = augmenter.apply(img)

    filename = f"yi_{idx:06d}.jpg"
    path = os.path.join(out_dir, filename)
    img.save(path, quality=92)
    return filename, text


class YiSynthesizer:
    def __init__(
        self,
        font_path: str,
        output_dir: str = "data/synthesized",
        corpus_dir: Optional[str] = "data/corpus",
    ):
        self.font_path = font_path
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.images_dir = self.output_dir / "images"
        self.images_dir.mkdir(exist_ok=True)

        self.generator = YiTextGenerator(corpus_dir)
        self.renderer = YiRenderer(font_path)
        self.info = get_system_info()

    def synthesize(
        self,
        count: int = 1000,
        min_len: int = 1,
        max_len: int = 20,
        intensity: float = 0.7,
        min_font_size: int = 28,
        max_font_size: int = 72,
        include_punct: bool = True,
        workers: Optional[int] = None,
        progress_callback: Optional[Callable[[int, int, str], None]] = None,
    ) -> dict:
        """
        主合成入口
        progress_callback(current, total, message)
        """
        start = time.time()
        if workers is None:
            workers = recommend_workers(self.info, "synthesis")

        # 生成文本
        texts = list(
            self.generator.generate_batch(
                count, min_len=min_len, max_len=max_len, include_punct=include_punct
            )
        )

        label_path = self.output_dir / "label.txt"
        # 如果已有，追加或覆盖（这里覆盖）
        labels = []

        tasks = []
        for i, text in enumerate(texts):
            tasks.append(
                (
                    i,
                    text,
                    str(self.images_dir),
                    self.font_path,
                    intensity,
                    min_font_size,
                    max_font_size,
                )
            )

        completed = 0
        with ProcessPoolExecutor(max_workers=workers) as executor:
            futures = {executor.submit(_worker_synthesize, t): t for t in tasks}
            for future in as_completed(futures):
                try:
                    filename, text = future.result()
                    labels.append(f"images/{filename}\t{text}")
                    completed += 1
                    if progress_callback:
                        progress_callback(
                            completed,
                            count,
                            f"已合成 {completed}/{count} 张",
                        )
                except Exception as e:
                    print(f"合成失败: {e}")

        # 写标签文件（PaddleOCR 格式）
        with open(label_path, "w", encoding="utf-8") as f:
            f.write("\n".join(labels))

        # 写元数据
        meta = {
            "count": completed,
            "min_len": min_len,
            "max_len": max_len,
            "intensity": intensity,
            "font": os.path.basename(self.font_path),
            "time_seconds": round(time.time() - start, 1),
            "workers": workers,
            "corpus_used": self.generator.get_corpus_stats(),
        }
        with open(self.output_dir / "meta.json", "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        return meta
