# -*- coding: utf-8 -*-
"""
凉山彝文图片识别系统 - 主入口
支持命令行演示 与 完整 GUI
打包后可独立运行（内置所有依赖）
"""

import sys
import os
import argparse


def get_root():
    """获取项目根目录（兼容源码运行和 PyInstaller 打包后）"""
    if getattr(sys, 'frozen', False):
        # PyInstaller 打包后
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))


ROOT = get_root()
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# 切换工作目录到程序所在位置，方便相对路径
os.chdir(ROOT)

from src.utils.performance import get_performance_summary, get_system_info, recommend_synthesis_counts


def print_banner():
    print("=" * 60)
    print("  凉山彝文图片识别系统  Liangshan Yi OCR  v0.1")
    print("=" * 60)
    print()
    print(get_performance_summary())
    print()


def demo_synthesis(count: int = 20):
    from src.synthesis.synthesizer import YiSynthesizer

    font_path = os.path.join(ROOT, "assets", "fonts", "NuosuSIL-Regular.ttf")
    if not os.path.exists(font_path):
        print("错误: 找不到字体文件")
        print("请从 https://software.sil.org/nuosu/ 下载 NuosuSIL-Regular.ttf")
        print("并放到 assets/fonts/ 目录")
        return

    synth = YiSynthesizer(
        font_path=font_path,
        output_dir=os.path.join(ROOT, "data", "synthesized"),
        corpus_dir=os.path.join(ROOT, "data", "corpus"),
    )

    def progress(cur, total, msg):
        print(f"\r{msg}", end="", flush=True)

    print(f"开始合成 {count} 张...")
    meta = synth.synthesize(
        count=count,
        min_len=1,
        max_len=12,
        intensity=0.75,
        progress_callback=progress,
    )
    print("\n合成完成!")
    print(meta)
    print(f"图片目录: {os.path.join(ROOT, 'data', 'synthesized', 'images')}")


def main():
    parser = argparse.ArgumentParser(description="凉山彝文图片识别系统")
    parser.add_argument("--gui", action="store_true", help="启动图形界面")
    parser.add_argument("--synth", type=int, default=0, help="命令行合成指定数量图片")
    parser.add_argument("--demo", action="store_true", help="快速演示合成少量图片")
    args = parser.parse_args()

    # 打包后的 GUI 程序默认无控制台，直接进 GUI
    if getattr(sys, 'frozen', False) and len(sys.argv) == 1:
        args.gui = True

    print_banner()

    if args.gui or (getattr(sys, 'frozen', False) and not args.demo and args.synth == 0):
        try:
            from src.gui.main_window import run_gui
            run_gui()
        except ImportError as e:
            print("无法启动 GUI，请先安装: pip install PyQt6")
            print(e)
            if not getattr(sys, 'frozen', False):
                sys.exit(1)
            input("按回车退出...")
    elif args.synth > 0:
        demo_synthesis(args.synth)
    elif args.demo:
        demo_synthesis(12)
    else:
        print("用法示例:")
        print("  python main.py --gui          # 启动完整图形界面")
        print("  python main.py --demo         # 快速演示合成")
        print("  python main.py --synth 500    # 命令行合成 500 张")
        print()
        print("默认启动 GUI（如果可用）...")
        try:
            from src.gui.main_window import run_gui
            run_gui()
        except Exception:
            print("GUI 不可用，运行演示模式...")
            demo_synthesis(10)


if __name__ == "__main__":
    main()
