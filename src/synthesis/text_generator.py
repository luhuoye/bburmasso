# -*- coding: utf-8 -*-
"""
凉山彝文文本生成器
支持随机生成 1 字到任意长度，也可从外部语料加载
"""

import random
import os
from typing import List, Optional, Iterator
from pathlib import Path

from src.utils.yi_chars import YI_SYLLABLES, PUNCTUATION, FULL_CHARSET, filter_yi_text


class YiTextGenerator:
    def __init__(self, corpus_dir: Optional[str] = None):
        self.corpus_dir = corpus_dir
        self.external_corpus: List[str] = []
        if corpus_dir and os.path.isdir(corpus_dir):
            self.load_corpus(corpus_dir)

    def load_corpus(self, corpus_dir: str) -> int:
        """从目录加载所有 .txt 语料文件，每行一句"""
        self.external_corpus.clear()
        path = Path(corpus_dir)
        for f in path.glob("*.txt"):
            try:
                with open(f, "r", encoding="utf-8") as fp:
                    for line in fp:
                        line = line.strip()
                        if not line:
                            continue
                        cleaned = filter_yi_text(line)
                        if cleaned:
                            self.external_corpus.append(cleaned)
            except Exception as e:
                print(f"加载语料失败 {f}: {e}")
        return len(self.external_corpus)

    def generate_random(
        self,
        min_len: int = 1,
        max_len: int = 20,
        include_punct: bool = True,
        prefer_corpus: bool = True,
    ) -> str:
        """
        生成一段彝文文本
        min_len / max_len: 字符数范围（含标点）
        """
        if prefer_corpus and self.external_corpus:
            # 有一定概率直接从语料取，再截断/扩展
            if random.random() < 0.6:
                base = random.choice(self.external_corpus)
                if min_len <= len(base) <= max_len:
                    return base
                if len(base) > max_len:
                    return base[:max_len]
                # 太短则补随机
                need = random.randint(min_len, max_len) - len(base)
                extra = self._random_syllables(need)
                return base + extra

        length = random.randint(min_len, max_len)
        return self._random_text(length, include_punct)

    def _random_syllables(self, n: int) -> str:
        return "".join(random.choices(YI_SYLLABLES, k=n))

    def _random_text(self, length: int, include_punct: bool) -> str:
        if length <= 0:
            return ""
        chars = []
        for i in range(length):
            if include_punct and i > 0 and i < length - 1 and random.random() < 0.08:
                chars.append(random.choice(PUNCTUATION))
            else:
                chars.append(random.choice(YI_SYLLABLES))
        return "".join(chars)

    def generate_batch(
        self,
        count: int,
        min_len: int = 1,
        max_len: int = 25,
        include_punct: bool = True,
    ) -> Iterator[str]:
        for _ in range(count):
            yield self.generate_random(min_len, max_len, include_punct)

    def get_corpus_stats(self) -> dict:
        if not self.external_corpus:
            return {"count": 0, "avg_len": 0}
        lengths = [len(s) for s in self.external_corpus]
        return {
            "count": len(self.external_corpus),
            "avg_len": sum(lengths) / len(lengths),
            "min_len": min(lengths),
            "max_len": max(lengths),
        }


if __name__ == "__main__":
    gen = YiTextGenerator()
    for i in range(5):
        print(gen.generate_random(1, 15))
