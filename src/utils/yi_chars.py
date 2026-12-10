# -*- coding: utf-8 -*-
"""
凉山规范彝文字符表 (Liangshan Standard Yi Syllables)
Unicode 范围: U+A000 – U+A48F
"""

import unicodedata
from typing import List, Set

# 完整音节范围
YI_START = 0xA000
YI_END = 0xA48F

# 常用标点（中文标点 + 部分全角）
PUNCTUATION = list("，。！？；：、“”‘’（）【】《》…—·")

def get_all_yi_syllables() -> List[str]:
    """获取所有有效的彝文音节字符"""
    chars = []
    for code in range(YI_START, YI_END + 1):
        char = chr(code)
        # 排除未分配和特殊控制
        cat = unicodedata.category(char)
        if cat.startswith("L") or cat == "Lo":  # Letter, other
            chars.append(char)
        elif code == 0xA015:  # 音节重复标记
            chars.append(char)
    return chars


def get_yi_charset() -> Set[str]:
    """返回字符集合，便于快速判断"""
    return set(get_all_yi_syllables())


# 预生成
YI_SYLLABLES: List[str] = get_all_yi_syllables()
YI_CHARSET: Set[str] = set(YI_SYLLABLES)

# 完整可用字符（音节 + 标点）
FULL_CHARSET: List[str] = YI_SYLLABLES + PUNCTUATION


def is_yi_char(c: str) -> bool:
    return c in YI_CHARSET


def filter_yi_text(text: str) -> str:
    """只保留彝文音节和标点"""
    return "".join(c for c in text if c in YI_CHARSET or c in PUNCTUATION or c.isspace())


if __name__ == "__main__":
    print(f"彝文音节数量: {len(YI_SYLLABLES)}")
    print("前20个:", "".join(YI_SYLLABLES[:20]))
    print("后10个:", "".join(YI_SYLLABLES[-10:]))
    print("标点:", "".join(PUNCTUATION))
