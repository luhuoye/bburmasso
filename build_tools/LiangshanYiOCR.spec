# -*- mode: python ; coding: utf-8 -*-
# PyInstaller 规格文件 - 凉山彝文 OCR
# 在 Windows 上使用: pyinstaller --noconfirm build_tools/LiangshanYiOCR.spec

import sys
from pathlib import Path

block_cipher = None
ROOT = Path(SPECPATH).parent   # 项目根目录

a = Analysis(
    ['../main.py'],
    pathex=[str(ROOT)],
    binaries=[],
    datas=[
        (str(ROOT / 'assets'), 'assets'),
        (str(ROOT / 'config'), 'config'),
        (str(ROOT / 'data' / 'corpus'), 'data/corpus'),
    ],
    hiddenimports=[
        # PyQt6
        'PyQt6',
        'PyQt6.QtCore',
        'PyQt6.QtGui',
        'PyQt6.QtWidgets',
        'PyQt6.sip',
        # 图像处理
        'cv2',
        'PIL',
        'PIL.Image',
        'PIL.ImageDraw',
        'PIL.ImageFont',
        'PIL.ImageFilter',
        'PIL.ImageEnhance',
        'PIL.ImageOps',
        'numpy',
        # 工具
        'psutil',
        'yaml',
        # 项目内部
        'src',
        'src.gui',
        'src.gui.main_window',
        'src.synthesis',
        'src.synthesis.synthesizer',
        'src.synthesis.renderer',
        'src.synthesis.augmenter',
        'src.synthesis.text_generator',
        'src.ocr',
        'src.ocr.paddle_wrapper',
        'src.ocr.evaluator',
        'src.ocr.trainer',
        'src.core',
        'src.core.pipeline',
        'src.utils',
        'src.utils.yi_chars',
        'src.utils.performance',
        # PaddleOCR 相关（可能需要根据实际安装情况补充）
        'paddle',
        'paddleocr',
        'paddlex',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'matplotlib',
        'tkinter',
        'IPython',
        'jupyter',
        'notebook',
        'sphinx',
        'pytest',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='LiangshanYiOCR',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,          # 无控制台窗口（GUI 程序）
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,              # 可换成 .ico 文件路径
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='LiangshanYiOCR',
)
