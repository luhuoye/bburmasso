# -*- coding: utf-8 -*-
"""
图片损坏效果：模糊、变形、黑影、折痕、水印、噪声、透视等
"""

import random
import math
from typing import Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps, ImageFont
import cv2


class ImageAugmenter:
    """对渲染好的彝文图片施加真实世界损坏效果"""

    def __init__(self, intensity: float = 0.7):
        """
        intensity: 0.0 ~ 1.0，整体损坏强度
        """
        self.intensity = max(0.0, min(1.0, intensity))

    def apply(self, img: Image.Image, seed: Optional[int] = None) -> Image.Image:
        if seed is not None:
            random.seed(seed)
            np.random.seed(seed)

        img = img.convert("RGB")
        arr = np.array(img)

        # 按概率依次施加多种效果
        if random.random() < 0.6 * self.intensity:
            arr = self._gaussian_blur(arr)
        if random.random() < 0.4 * self.intensity:
            arr = self._motion_blur(arr)
        if random.random() < 0.5 * self.intensity:
            arr = self._perspective(arr)
        if random.random() < 0.45 * self.intensity:
            arr = self._elastic_deform(arr)
        if random.random() < 0.5 * self.intensity:
            arr = self._add_shadow(arr)
        if random.random() < 0.35 * self.intensity:
            arr = self._add_crease(arr)
        if random.random() < 0.4 * self.intensity:
            arr = self._add_noise(arr)
        if random.random() < 0.3 * self.intensity:
            arr = self._add_watermark(arr)
        if random.random() < 0.35 * self.intensity:
            arr = self._uneven_lighting(arr)
        if random.random() < 0.25 * self.intensity:
            arr = self._jpeg_compress(arr)
        if random.random() < 0.3 * self.intensity:
            arr = self._rotate_small(arr)

        return Image.fromarray(arr.astype(np.uint8))

    def _gaussian_blur(self, arr: np.ndarray) -> np.ndarray:
        k = random.choice([3, 5, 7])
        return cv2.GaussianBlur(arr, (k, k), random.uniform(0.5, 1.8) * self.intensity)

    def _motion_blur(self, arr: np.ndarray) -> np.ndarray:
        size = random.randint(5, 15)
        kernel = np.zeros((size, size))
        if random.random() < 0.5:
            kernel[size // 2, :] = 1.0
        else:
            kernel[:, size // 2] = 1.0
        kernel /= size
        return cv2.filter2D(arr, -1, kernel)

    def _perspective(self, arr: np.ndarray) -> np.ndarray:
        h, w = arr.shape[:2]
        max_offset = int(min(h, w) * 0.08 * self.intensity)
        pts1 = np.float32([[0, 0], [w, 0], [0, h], [w, h]])
        pts2 = np.float32([
            [random.randint(0, max_offset), random.randint(0, max_offset)],
            [w - random.randint(0, max_offset), random.randint(0, max_offset)],
            [random.randint(0, max_offset), h - random.randint(0, max_offset)],
            [w - random.randint(0, max_offset), h - random.randint(0, max_offset)],
        ])
        M = cv2.getPerspectiveTransform(pts1, pts2)
        return cv2.warpPerspective(arr, M, (w, h), borderMode=cv2.BORDER_REPLICATE)

    def _elastic_deform(self, arr: np.ndarray) -> np.ndarray:
        """简单弹性变形"""
        h, w = arr.shape[:2]
        alpha = random.uniform(20, 60) * self.intensity
        sigma = random.uniform(4, 8)
        dx = cv2.GaussianBlur((np.random.rand(h, w) * 2 - 1).astype(np.float32), (0, 0), sigma) * alpha
        dy = cv2.GaussianBlur((np.random.rand(h, w) * 2 - 1).astype(np.float32), (0, 0), sigma) * alpha
        x, y = np.meshgrid(np.arange(w), np.arange(h))
        map_x = (x + dx).astype(np.float32)
        map_y = (y + dy).astype(np.float32)
        return cv2.remap(arr, map_x, map_y, interpolation=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    def _add_shadow(self, arr: np.ndarray) -> np.ndarray:
        h, w = arr.shape[:2]
        overlay = arr.astype(np.float32)
        # 随机方向渐变阴影
        direction = random.choice(["left", "right", "top", "bottom", "diag"])
        if direction == "left":
            gradient = np.linspace(0.55, 1.0, w)
            overlay *= gradient[np.newaxis, :, np.newaxis]
        elif direction == "right":
            gradient = np.linspace(1.0, 0.55, w)
            overlay *= gradient[np.newaxis, :, np.newaxis]
        elif direction == "top":
            gradient = np.linspace(0.55, 1.0, h)
            overlay *= gradient[:, np.newaxis, np.newaxis]
        elif direction == "bottom":
            gradient = np.linspace(1.0, 0.55, h)
            overlay *= gradient[:, np.newaxis, np.newaxis]
        else:
            # 对角线
            y, x = np.ogrid[:h, :w]
            gradient = (x / w + y / h) / 2
            gradient = 0.6 + 0.4 * gradient
            overlay *= gradient[:, :, np.newaxis]
        return np.clip(overlay, 0, 255).astype(np.uint8)

    def _add_crease(self, arr: np.ndarray) -> np.ndarray:
        """模拟折痕 / 纸张褶皱"""
        h, w = arr.shape[:2]
        overlay = arr.astype(np.float32)
        # 几条随机折痕线
        num_creases = random.randint(1, 3)
        for _ in range(num_creases):
            if random.random() < 0.5:
                # 垂直折痕
                x = random.randint(w // 5, 4 * w // 5)
                width = random.randint(2, 6)
                strength = random.uniform(0.7, 0.9)
                for dx in range(-width, width + 1):
                    xx = np.clip(x + dx, 0, w - 1)
                    factor = 1.0 - (1.0 - strength) * (1 - abs(dx) / (width + 1))
                    overlay[:, xx, :] *= factor
            else:
                # 水平折痕
                y = random.randint(h // 5, 4 * h // 5)
                width = random.randint(2, 5)
                strength = random.uniform(0.75, 0.92)
                for dy in range(-width, width + 1):
                    yy = np.clip(y + dy, 0, h - 1)
                    factor = 1.0 - (1.0 - strength) * (1 - abs(dy) / (width + 1))
                    overlay[yy, :, :] *= factor
        return np.clip(overlay, 0, 255).astype(np.uint8)

    def _add_noise(self, arr: np.ndarray) -> np.ndarray:
        noise_type = random.choice(["gaussian", "salt_pepper", "speckle"])
        if noise_type == "gaussian":
            mean = 0
            sigma = random.uniform(5, 18) * self.intensity
            noise = np.random.normal(mean, sigma, arr.shape)
            return np.clip(arr.astype(np.float32) + noise, 0, 255).astype(np.uint8)
        elif noise_type == "salt_pepper":
            out = arr.copy()
            amount = 0.01 * self.intensity
            # salt
            num = int(amount * arr.size * 0.5)
            coords = [np.random.randint(0, i - 1, num) for i in arr.shape[:2]]
            out[coords[0], coords[1], :] = 255
            # pepper
            coords = [np.random.randint(0, i - 1, num) for i in arr.shape[:2]]
            out[coords[0], coords[1], :] = 0
            return out
        else:
            noise = np.random.randn(*arr.shape) * random.uniform(0.05, 0.15) * self.intensity
            return np.clip(arr.astype(np.float32) * (1 + noise), 0, 255).astype(np.uint8)

    def _add_watermark(self, arr: np.ndarray) -> np.ndarray:
        h, w = arr.shape[:2]
        img = Image.fromarray(arr)
        overlay = Image.new("RGBA", img.size, (255, 255, 255, 0))
        draw = ImageDraw.Draw(overlay)
        text = random.choice(["彝文", "Yi", "SAMPLE", "凉山", "TEST", "©"])
        try:
            font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", random.randint(16, 36))
        except Exception:
            font = ImageFont.load_default()
        # 随机位置与透明度
        x = random.randint(10, max(11, w - 80))
        y = random.randint(5, max(6, h - 30))
        alpha = random.randint(30, 90)
        draw.text((x, y), text, font=font, fill=(128, 128, 128, alpha))
        # 旋转一点
        angle = random.uniform(-25, 25)
        overlay = overlay.rotate(angle, expand=False)
        img = img.convert("RGBA")
        combined = Image.alpha_composite(img, overlay)
        return np.array(combined.convert("RGB"))

    def _uneven_lighting(self, arr: np.ndarray) -> np.ndarray:
        h, w = arr.shape[:2]
        y, x = np.ogrid[:h, :w]
        cx, cy = random.randint(0, w), random.randint(0, h)
        dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
        max_dist = np.sqrt(w ** 2 + h ** 2)
        mask = 0.7 + 0.3 * (1 - dist / max_dist)
        mask = np.clip(mask, 0.6, 1.1)
        return np.clip(arr.astype(np.float32) * mask[:, :, np.newaxis], 0, 255).astype(np.uint8)

    def _jpeg_compress(self, arr: np.ndarray) -> np.ndarray:
        quality = random.randint(25, 70)
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        _, enc = cv2.imencode(".jpg", arr, encode_param)
        return cv2.imdecode(enc, cv2.IMREAD_COLOR)

    def _rotate_small(self, arr: np.ndarray) -> np.ndarray:
        angle = random.uniform(-8, 8) * self.intensity
        h, w = arr.shape[:2]
        M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
        return cv2.warpAffine(arr, M, (w, h), borderMode=cv2.BORDER_REPLICATE)
