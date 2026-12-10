# -*- coding: utf-8 -*-
"""
使用 NuosuSIL（或兼容彝文字体）渲染彝文图片
"""

import os
import random
from pathlib import Path
from typing import Tuple, Optional

from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance


class YiRenderer:
    def __init__(self, font_path: str, default_font_size: int = 48):
        self.font_path = font_path
        self.default_font_size = default_font_size
        if not os.path.exists(font_path):
            raise FileNotFoundError(
                f"字体文件不存在: {font_path}\n"
                "请从 https://software.sil.org/nuosu/ 下载 NuosuSIL-Regular.ttf "
                "并放到 assets/fonts/ 目录"
            )
        # 预加载几个常用字号
        self._font_cache = {}

    def get_font(self, size: int) -> ImageFont.FreeTypeFont:
        if size not in self._font_cache:
            self._font_cache[size] = ImageFont.truetype(self.font_path, size)
        return self._font_cache[size]

    def render(
        self,
        text: str,
        font_size: Optional[int] = None,
        text_color: Tuple[int, int, int] = (20, 20, 20),
        bg_color: Tuple[int, int, int] = (255, 255, 255),
        padding: int = 20,
        max_width: Optional[int] = None,
    ) -> Image.Image:
        """
        渲染单行或自动换行文本
        返回 RGB 图片
        """
        if not text:
            text = " "
        font_size = font_size or self.default_font_size
        font = self.get_font(font_size)

        # 计算文字尺寸
        dummy = Image.new("RGB", (1, 1))
        draw = ImageDraw.Draw(dummy)
        bbox = draw.textbbox((0, 0), text, font=font)
        text_w = bbox[2] - bbox[0]
        text_h = bbox[3] - bbox[1]

        # 画布大小
        img_w = text_w + padding * 2
        img_h = text_h + padding * 2
        if max_width and img_w > max_width:
            # 简单缩放字号
            scale = max_width / img_w
            font_size = max(12, int(font_size * scale))
            font = self.get_font(font_size)
            bbox = draw.textbbox((0, 0), text, font=font)
            text_w = bbox[2] - bbox[0]
            text_h = bbox[3] - bbox[1]
            img_w = text_w + padding * 2
            img_h = text_h + padding * 2

        img = Image.new("RGB", (img_w, img_h), bg_color)
        draw = ImageDraw.Draw(img)
        draw.text((padding, padding), text, font=font, fill=text_color)
        return img

    def render_varied(
        self,
        text: str,
        min_size: int = 28,
        max_size: int = 72,
        bg_colors: Optional[list] = None,
        text_colors: Optional[list] = None,
    ) -> Image.Image:
        """随机字号 + 颜色变体"""
        size = random.randint(min_size, max_size)
        bg = random.choice(bg_colors or [(255, 255, 255), (250, 248, 240), (245, 245, 245)])
        fg = random.choice(text_colors or [(10, 10, 10), (30, 30, 30), (50, 40, 30)])
        return self.render(text, font_size=size, bg_color=bg, text_color=fg)
