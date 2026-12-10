# 凉山彝文图片识别系统 (Liangshan Yi OCR)


## 电脑有问题时：GitHub 云端一键打包

本仓库已配置 GitHub Actions。把代码推送到 GitHub 后：

1. 打开仓库 → Actions → Build Windows App → Run workflow
2. 等待完成后下载 Artifacts 中的 `LiangshanYiOCR-Windows.zip`
3. 解压即可得到内置全部依赖的 Windows 独立软件

详细步骤见：`打包成独立软件详细步骤.txt`


专为凉山规范彝文设计的 Windows 桌面软件，集 **数据合成、模型练习、能力测试、全自动流水线** 于一体。

## 功能一览

| 功能 | 说明 |
|------|------|
| ① 一键合成 | 生成带真实损坏效果的彝文图片（1字~任意长度），支持导入外部语料 |
| ② 练习 | 识别练习（人工校验）+ 真正微调 PaddleOCR 的数据集准备与命令生成 |
| ③ 能力测试 | 自动计算准确率与 CER |
| ④ 一条龙 | 合成 → 划分 → 准备微调 → 测试，全自动 |

- 字体：NuosuSIL-Regular（推荐）或兼容彝文字体
- 损坏效果：模糊、运动模糊、透视/弹性变形、黑影、折痕、水印、噪声、光照不均、JPEG 压缩、旋转等
- 性能自适应：根据 CPU/内存/GPU 自动推荐合成数量与并发

## 环境要求

- Windows 10/11（推荐）
- Python 3.9+
- 建议 8GB+ 内存
- 可选 NVIDIA GPU（加速识别与训练）

## 安装

```bash
cd LiangshanYiOCR
pip install -r requirements.txt

# 强烈建议使用官方 NuosuSIL 字体
# 下载地址：https://software.sil.org/nuosu/
# 把 NuosuSIL-Regular.ttf 放到 assets/fonts/ 目录
```

## 使用方法

### 图形界面（推荐）

```bash
python main.py --gui
```

### 命令行

```bash
python main.py --demo          # 快速演示合成
python main.py --synth 500     # 合成 500 张
```

## 外部语料

把真实凉山彝文句子的 `.txt` 文件（每行一句）放到 `data/corpus/` 目录即可自动使用。

## 打包成独立 Windows 程序（所有依赖内置）

用户无需安装 Python，解压即用。

### 方法一：使用一键脚本（推荐）

在 **Windows** 电脑上打开命令行，进入项目目录后执行：

```bat
build_tools\build_windows.bat
```

脚本会自动安装依赖并打包。完成后得到：

```
dist\LiangshanYiOCR\
    LiangshanYiOCR.exe      ← 双击运行
    各种依赖库和资源文件
```

把整个 `LiangshanYiOCR` 文件夹发给用户即可。

### 方法二：手动打包

```bat
pip install pyinstaller paddlepaddle paddleocr PyQt6 opencv-python-headless pillow numpy psutil pyyaml
pyinstaller --noconfirm build_tools\LiangshanYiOCR.spec
```

### 重要说明

1. **体积较大**：因为内置了 PaddleOCR / PaddlePaddle，完整包通常在 800MB ~ 2GB 左右。
2. 首次在目标电脑运行时，杀毒软件可能报警（PyInstaller 常见现象），添加信任即可。
3. 如需更小体积，可暂时去掉 paddleocr 相关功能，只保留合成部分。
4. 字体文件已包含在包内。正式发布前建议替换为官方 NuosuSIL-Regular.ttf。

## 项目结构

```
LiangshanYiOCR/
├── main.py
├── requirements.txt
├── README.md
├── assets/fonts/          # NuosuSIL-Regular.ttf
├── config/settings.yaml
├── data/
│   ├── corpus/            # 外部语料
│   ├── synthesized/       # 合成图片 + label.txt
│   └── models/
└── src/
    ├── gui/               # PyQt6 界面
    ├── synthesis/         # 文本生成 + 渲染 + 损坏
    ├── ocr/               # PaddleOCR 封装、评估、练习
    ├── core/pipeline.py   # 一条龙
    └── utils/             # 字符表、性能检测
```

## 注意事项

1. 首次使用请替换为官方 **NuosuSIL-Regular.ttf** 以获得最佳字形。
2. 真正微调 PaddleOCR 需要额外准备配置文件和预训练模型，软件会生成数据集与训练命令。
3. 完整训练对硬件要求较高，建议有 GPU 的机器进行。

## 许可证

- 本项目代码：MIT
- 字体：SIL Open Font License
- PaddleOCR：遵循其官方许可证

欢迎贡献真实凉山彝文语料与改进建议！