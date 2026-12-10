# -*- coding: utf-8 -*-
"""
练习（微调）模块
真正调用 PaddleOCR 训练需要较完整的配置与环境，这里提供：
1. 数据集准备
2. 字典生成
3. 训练命令生成 / 简单调用入口
4. 识别练习（人工校验模式）
"""

import os
import subprocess
from pathlib import Path
from typing import Optional, Callable, Dict

from src.ocr.paddle_wrapper import prepare_rec_dataset, build_yi_dict


class PracticeManager:
    def __init__(self, data_dir: str = "data/synthesized", models_dir: str = "data/models"):
        self.data_dir = Path(data_dir)
        self.models_dir = Path(models_dir)
        self.models_dir.mkdir(parents=True, exist_ok=True)

    def prepare_dataset(self, train_ratio: float = 0.8, val_ratio: float = 0.1) -> Dict[str, str]:
        label_file = self.data_dir / "label.txt"
        if not label_file.exists():
            raise FileNotFoundError(f"找不到标签文件: {label_file}，请先合成数据")
        split_dir = self.data_dir / "split"
        return prepare_rec_dataset(str(label_file), str(split_dir), train_ratio, val_ratio)

    def generate_dict(self) -> str:
        return build_yi_dict(str(self.models_dir / "yi_dict.txt"))

    def generate_train_command(
        self,
        config_template: Optional[str] = None,
        epochs: int = 5,
        batch_size: int = 32,
        learning_rate: float = 0.001,
        use_gpu: bool = False,
    ) -> str:
        """
        生成可直接运行的 PaddleOCR 训练命令（用户可复制到终端执行）
        完整微调建议用户参考官方文档修改 configs。
        """
        dict_path = self.generate_dict()
        split = self.prepare_dataset()

        cmd = f"""# 请确保已安装 paddlepaddle 与 paddleocr
# 建议参考 PaddleOCR 官方 rec 训练文档，把下面路径替换进配置文件

# 字典文件: {dict_path}
# 训练集: {split.get('train')}
# 验证集: {split.get('val')}
# 测试集: {split.get('test')}

# 示例启动命令（需先准备好 yml 配置）:
# python tools/train.py -c configs/rec/your_yi_config.yml \\
#   -o Global.epoch_num={epochs} \\
#      Global.pretrained_model=你的预训练模型 \\
#      Train.loader.batch_size_per_card={batch_size} \\
#      Optimizer.lr.learning_rate={learning_rate}
"""
        return cmd

    def run_recognition_practice(
        self,
        image_path: str,
        ocr_wrapper,
        user_input: Optional[str] = None,
    ) -> Dict:
        """
        单张图片识别练习
        如果提供 user_input，则与识别结果对比；否则只返回识别结果供人工查看
        """
        preds = ocr_wrapper.recognize(image_path)
        pred_text = "".join([t for t, conf in preds]) if preds else ""
        confs = [conf for _, conf in preds] if preds else []

        result = {
            "image": image_path,
            "pred": pred_text,
            "avg_confidence": sum(confs) / len(confs) if confs else 0.0,
            "details": preds,
        }
        if user_input is not None:
            from src.ocr.evaluator import cer
            result["user_input"] = user_input
            result["exact_match"] = user_input == pred_text
            result["cer"] = cer(pred_text, user_input)
        return result
