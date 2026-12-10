# -*- coding: utf-8 -*-
"""
一条龙全自动流水线：合成 → 划分 → 练习准备 → 测试
"""

import os
from pathlib import Path
from typing import Optional, Callable, Dict, Any

from src.synthesis.synthesizer import YiSynthesizer
from src.ocr.trainer import PracticeManager
from src.ocr.paddle_wrapper import PaddleOCRWrapper
from src.ocr.evaluator import evaluate_from_label
from src.utils.performance import get_system_info, recommend_synthesis_counts, recommend_workers


class FullPipeline:
    def __init__(
        self,
        font_path: str,
        work_dir: str = "data",
        progress_callback: Optional[Callable[[str, int, int, str], None]] = None,
    ):
        """
        progress_callback(stage, current, total, message)
        stage: "synthesis" | "split" | "practice" | "test"
        """
        self.font_path = font_path
        self.work_dir = Path(work_dir)
        self.synth_dir = self.work_dir / "synthesized"
        self.models_dir = self.work_dir / "models"
        self.progress_callback = progress_callback
        self.info = get_system_info()

    def _report(self, stage: str, current: int, total: int, msg: str):
        if self.progress_callback:
            self.progress_callback(stage, current, total, msg)

    def run(
        self,
        synth_count: Optional[int] = None,
        intensity: float = 0.7,
        min_len: int = 1,
        max_len: int = 20,
        do_test: bool = True,
        use_gpu: bool = False,
    ) -> Dict[str, Any]:
        results = {}

        # 1. 合成
        min_c, default_c, _, max_c = recommend_synthesis_counts(self.info)
        count = synth_count or default_c
        count = max(min_c, min(count, max_c))

        self._report("synthesis", 0, count, f"开始合成 {count} 张图片...")

        synth = YiSynthesizer(
            font_path=self.font_path,
            output_dir=str(self.synth_dir),
            corpus_dir=str(self.work_dir / "corpus"),
        )

        def synth_progress(cur, total, msg):
            self._report("synthesis", cur, total, msg)

        meta = synth.synthesize(
            count=count,
            min_len=min_len,
            max_len=max_len,
            intensity=intensity,
            progress_callback=synth_progress,
        )
        results["synthesis"] = meta
        self._report("synthesis", count, count, "合成完成")

        # 2. 划分数据集
        self._report("split", 0, 1, "划分训练/验证/测试集...")
        practice = PracticeManager(str(self.synth_dir), str(self.models_dir))
        split_paths = practice.prepare_dataset()
        dict_path = practice.generate_dict()
        results["split"] = split_paths
        results["dict"] = dict_path
        self._report("split", 1, 1, "划分完成")

        # 3. 练习准备（生成训练命令；真正训练由用户或后续扩展触发）
        self._report("practice", 0, 1, "准备练习环境...")
        train_cmd = practice.generate_train_command(use_gpu=use_gpu)
        results["train_command"] = train_cmd
        self._report("practice", 1, 1, "练习准备完成（可复制命令进行微调）")

        # 4. 能力测试（使用当前可用的 OCR 模型）
        if do_test:
            self._report("test", 0, 1, "开始能力测试...")
            ocr = PaddleOCRWrapper(use_gpu=use_gpu)
            if ocr.is_available():
                def test_progress(cur, total, msg):
                    self._report("test", cur, total, msg)

                # 使用测试集
                test_label = split_paths.get("test")
                if test_label and os.path.exists(test_label):
                    summary = evaluate_from_label(
                        test_label,
                        str(self.synth_dir),
                        ocr,
                        progress_callback=test_progress,
                    )
                    results["test"] = {
                        "accuracy": summary["accuracy"],
                        "avg_cer": summary["avg_cer"],
                        "total": summary["total"],
                        "exact_match": summary["exact_match"],
                    }
                else:
                    results["test"] = {"error": "测试集为空"}
            else:
                results["test"] = {"error": "PaddleOCR 未安装或不可用，跳过自动测试"}
            self._report("test", 1, 1, "测试完成")

        return results
