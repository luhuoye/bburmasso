# -*- coding: utf-8 -*-
"""
主窗口 - PyQt6
四个功能页：合成、练习、测试、一条龙
"""

import os
import sys
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QPushButton, QLabel, QSpinBox, QDoubleSpinBox,
    QTextEdit, QProgressBar, QFileDialog, QGroupBox, QFormLayout,
    QCheckBox, QComboBox, QMessageBox, QSplitter
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal
from PyQt6.QtGui import QFont

def get_root():
    """兼容源码运行和 PyInstaller 打包"""
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).resolve().parents[2]

ROOT = get_root()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
os.chdir(ROOT)

from src.utils.performance import get_system_info, get_performance_summary, recommend_synthesis_counts
from src.synthesis.synthesizer import YiSynthesizer
from src.core.pipeline import FullPipeline
from src.ocr.paddle_wrapper import PaddleOCRWrapper
from src.ocr.evaluator import evaluate_from_label
from src.ocr.trainer import PracticeManager


class WorkerThread(QThread):
    """通用后台任务线程"""
    progress = pyqtSignal(int, int, str)  # current, total, msg
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(self, target, *args, **kwargs):
        super().__init__()
        self.target = target
        self.args = args
        self.kwargs = kwargs

    def run(self):
        try:
            result = self.target(*self.args, **self.kwargs)
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("凉山彝文图片识别系统  Liangshan Yi OCR")
        self.resize(980, 720)

        self.info = get_system_info()
        self.min_c, self.default_c, self.rec_c, self.max_c = recommend_synthesis_counts(self.info)

        self.font_path = str(ROOT / "assets" / "fonts" / "NuosuSIL-Regular.ttf")
        self.work_dir = str(ROOT / "data")

        self._build_ui()
        self._update_perf_label()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # 顶部性能信息
        self.perf_label = QLabel()
        self.perf_label.setStyleSheet("background:#2b2b2b; color:#ddd; padding:8px; border-radius:4px;")
        layout.addWidget(self.perf_label)

        # 标签页
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.tabs.addTab(self._build_synth_tab(), "① 数据合成")
        self.tabs.addTab(self._build_practice_tab(), "② 练习")
        self.tabs.addTab(self._build_test_tab(), "③ 能力测试")
        self.tabs.addTab(self._build_pipeline_tab(), "④ 一条龙全自动")

        # 底部日志
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(160)
        layout.addWidget(QLabel("运行日志"))
        layout.addWidget(self.log)

    def _update_perf_label(self):
        text = get_performance_summary().replace("\n", "  |  ")
        self.perf_label.setText(text)

    def log_msg(self, msg: str):
        self.log.append(msg)
        self.log.verticalScrollBar().setValue(self.log.verticalScrollBar().maximum())

    # ---------- 合成页 ----------
    def _build_synth_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        form = QFormLayout()
        self.spin_count = QSpinBox()
        self.spin_count.setRange(self.min_c, self.max_c)
        self.spin_count.setValue(self.default_c)
        form.addRow("合成数量:", self.spin_count)

        self.spin_min_len = QSpinBox()
        self.spin_min_len.setRange(1, 50)
        self.spin_min_len.setValue(1)
        form.addRow("最小长度:", self.spin_min_len)

        self.spin_max_len = QSpinBox()
        self.spin_max_len.setRange(1, 100)
        self.spin_max_len.setValue(20)
        form.addRow("最大长度:", self.spin_max_len)

        self.spin_intensity = QDoubleSpinBox()
        self.spin_intensity.setRange(0.0, 1.0)
        self.spin_intensity.setSingleStep(0.05)
        self.spin_intensity.setValue(0.7)
        form.addRow("损坏强度:", self.spin_intensity)

        self.chk_punct = QCheckBox("包含标点")
        self.chk_punct.setChecked(True)
        form.addRow(self.chk_punct)

        layout.addLayout(form)

        btn_layout = QHBoxLayout()
        self.btn_synth = QPushButton("一键合成")
        self.btn_synth.clicked.connect(self.on_synthesize)
        btn_layout.addWidget(self.btn_synth)

        btn_corpus = QPushButton("导入语料目录...")
        btn_corpus.clicked.connect(self.on_import_corpus)
        btn_layout.addWidget(btn_corpus)
        layout.addLayout(btn_layout)

        self.synth_progress = QProgressBar()
        layout.addWidget(self.synth_progress)

        tip = QLabel(f"根据当前电脑性能，推荐合成数量范围：{self.min_c} ~ {self.max_c}（默认 {self.default_c}）")
        tip.setStyleSheet("color:#888;")
        layout.addWidget(tip)
        layout.addStretch()
        return w

    def on_import_corpus(self):
        d = QFileDialog.getExistingDirectory(self, "选择语料目录（包含 .txt 文件）")
        if d:
            from src.synthesis.text_generator import YiTextGenerator
            gen = YiTextGenerator(d)
            n = gen.load_corpus(d)
            self.log_msg(f"已加载语料目录: {d}，共 {n} 句")

    def on_synthesize(self):
        self.btn_synth.setEnabled(False)
        self.synth_progress.setValue(0)
        count = self.spin_count.value()

        def task():
            synth = YiSynthesizer(
                font_path=self.font_path,
                output_dir=os.path.join(self.work_dir, "synthesized"),
                corpus_dir=os.path.join(self.work_dir, "corpus"),
            )
            def cb(cur, total, msg):
                self.synth_progress.setValue(int(cur / total * 100))
                # 注意：跨线程更新 UI 需用信号，这里简化
            return synth.synthesize(
                count=count,
                min_len=self.spin_min_len.value(),
                max_len=self.spin_max_len.value(),
                intensity=self.spin_intensity.value(),
                include_punct=self.chk_punct.isChecked(),
                progress_callback=cb,
            )

        self.worker = WorkerThread(task)
        self.worker.finished.connect(self._on_synth_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()
        self.log_msg(f"开始合成 {count} 张图片...")

    def _on_synth_finished(self, meta):
        self.btn_synth.setEnabled(True)
        self.synth_progress.setValue(100)
        self.log_msg(f"合成完成！共 {meta.get('count')} 张，耗时 {meta.get('time_seconds')} 秒")
        QMessageBox.information(self, "完成", f"成功合成 {meta.get('count')} 张图片")

    # ---------- 练习页 ----------
    def _build_practice_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        layout.addWidget(QLabel("练习模式："))
        self.combo_practice = QComboBox()
        self.combo_practice.addItems([
            "识别练习（人工校验）",
            "准备微调数据集 + 生成训练命令"
        ])
        layout.addWidget(self.combo_practice)

        self.btn_practice = QPushButton("开始练习 / 准备")
        self.btn_practice.clicked.connect(self.on_practice)
        layout.addWidget(self.btn_practice)

        self.practice_text = QTextEdit()
        self.practice_text.setPlaceholderText("这里会显示识别结果或训练命令...")
        layout.addWidget(self.practice_text)
        return w

    def on_practice(self):
        mode = self.combo_practice.currentIndex()
        if mode == 1:
            try:
                pm = PracticeManager(
                    os.path.join(self.work_dir, "synthesized"),
                    os.path.join(self.work_dir, "models"),
                )
                split = pm.prepare_dataset()
                cmd = pm.generate_train_command()
                self.practice_text.setPlainText(
                    "数据集已划分:\n" + str(split) + "\n\n" + cmd
                )
                self.log_msg("微调数据集准备完成")
            except Exception as e:
                self.log_msg(f"错误: {e}")
                QMessageBox.warning(self, "错误", str(e))
        else:
            # 简单识别练习：选择一张图片
            path, _ = QFileDialog.getOpenFileName(self, "选择彝文图片", "", "Images (*.jpg *.png)")
            if path:
                ocr = PaddleOCRWrapper()
                if not ocr.is_available():
                    QMessageBox.warning(self, "提示", "未安装 PaddleOCR，无法识别。\n请先 pip install paddleocr paddlepaddle")
                    return
                preds = ocr.recognize(path)
                text = "".join([t for t, c in preds]) if preds else "(无结果)"
                self.practice_text.setPlainText(f"图片: {path}\n识别结果: {text}\n\n详细:\n{preds}")
                self.log_msg(f"识别完成: {text}")

    # ---------- 测试页 ----------
    def _build_test_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        self.btn_test = QPushButton("使用已合成数据一键测试")
        self.btn_test.clicked.connect(self.on_test)
        layout.addWidget(self.btn_test)

        self.test_progress = QProgressBar()
        layout.addWidget(self.test_progress)

        self.test_result = QTextEdit()
        self.test_result.setReadOnly(True)
        layout.addWidget(self.test_result)
        return w

    def on_test(self):
        label = os.path.join(self.work_dir, "synthesized", "label.txt")
        if not os.path.exists(label):
            QMessageBox.warning(self, "提示", "请先合成数据")
            return

        self.btn_test.setEnabled(False)
        ocr = PaddleOCRWrapper()
        if not ocr.is_available():
            self.btn_test.setEnabled(True)
            QMessageBox.warning(self, "提示", "未安装 PaddleOCR")
            return

        def task():
            return evaluate_from_label(
                label,
                os.path.join(self.work_dir, "synthesized"),
                ocr,
            )

        self.worker = WorkerThread(task)
        self.worker.finished.connect(self._on_test_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()
        self.log_msg("开始能力测试...")

    def _on_test_finished(self, summary):
        self.btn_test.setEnabled(True)
        self.test_progress.setValue(100)
        text = (
            f"测试样本数: {summary['total']}\n"
            f"完全匹配: {summary['exact_match']}\n"
            f"准确率: {summary['accuracy']*100:.2f}%\n"
            f"平均 CER: {summary['avg_cer']:.4f}\n"
        )
        self.test_result.setPlainText(text)
        self.log_msg(f"测试完成，准确率 {summary['accuracy']*100:.2f}%")

    # ---------- 一条龙 ----------
    def _build_pipeline_tab(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)

        form = QFormLayout()
        self.pipe_count = QSpinBox()
        self.pipe_count.setRange(self.min_c, self.max_c)
        self.pipe_count.setValue(self.default_c)
        form.addRow("合成数量:", self.pipe_count)

        self.pipe_intensity = QDoubleSpinBox()
        self.pipe_intensity.setRange(0.0, 1.0)
        self.pipe_intensity.setValue(0.7)
        form.addRow("损坏强度:", self.pipe_intensity)

        self.pipe_do_test = QCheckBox("完成后自动测试")
        self.pipe_do_test.setChecked(True)
        form.addRow(self.pipe_do_test)

        layout.addLayout(form)

        self.btn_pipeline = QPushButton("启动一条龙全自动")
        self.btn_pipeline.clicked.connect(self.on_pipeline)
        layout.addWidget(self.btn_pipeline)

        self.pipe_progress = QProgressBar()
        layout.addWidget(self.pipe_progress)

        self.pipe_log = QTextEdit()
        self.pipe_log.setReadOnly(True)
        layout.addWidget(self.pipe_log)
        return w

    def on_pipeline(self):
        self.btn_pipeline.setEnabled(False)
        self.pipe_progress.setValue(0)

        def task():
            def cb(stage, cur, total, msg):
                # 简化进度
                pass
            pipe = FullPipeline(
                font_path=self.font_path,
                work_dir=self.work_dir,
                progress_callback=cb,
            )
            return pipe.run(
                synth_count=self.pipe_count.value(),
                intensity=self.pipe_intensity.value(),
                do_test=self.pipe_do_test.isChecked(),
            )

        self.worker = WorkerThread(task)
        self.worker.finished.connect(self._on_pipeline_finished)
        self.worker.error.connect(self._on_error)
        self.worker.start()
        self.log_msg("一条龙流水线启动...")
        self.pipe_log.append("流水线运行中，请稍候...")

    def _on_pipeline_finished(self, results):
        self.btn_pipeline.setEnabled(True)
        self.pipe_progress.setValue(100)
        self.pipe_log.append(str(results))
        self.log_msg("一条龙完成")
        QMessageBox.information(self, "完成", "一条龙流程已结束，请查看日志")

    def _on_error(self, msg):
        self.log_msg(f"错误: {msg}")
        QMessageBox.critical(self, "错误", msg)
        self.btn_synth.setEnabled(True)
        self.btn_test.setEnabled(True)
        self.btn_pipeline.setEnabled(True)


def run_gui():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    run_gui()
