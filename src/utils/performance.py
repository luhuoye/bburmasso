# -*- coding: utf-8 -*-
"""
电脑性能检测与任务参数自适应
"""

import os
import platform
from dataclasses import dataclass
from typing import Optional, Tuple

try:
    import psutil
except ImportError:
    psutil = None

try:
    import torch
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False


@dataclass
class SystemInfo:
    cpu_count: int
    logical_cores: int
    memory_gb: float
    available_memory_gb: float
    has_gpu: bool
    gpu_name: Optional[str] = None
    gpu_memory_gb: Optional[float] = None
    platform: str = platform.system()


def get_system_info() -> SystemInfo:
    if psutil is None:
        # 回退
        return SystemInfo(
            cpu_count=os.cpu_count() or 4,
            logical_cores=os.cpu_count() or 4,
            memory_gb=8.0,
            available_memory_gb=4.0,
            has_gpu=False,
        )

    mem = psutil.virtual_memory()
    cpu_count = psutil.cpu_count(logical=False) or 4
    logical = psutil.cpu_count(logical=True) or 4

    has_gpu = False
    gpu_name = None
    gpu_mem = None

    if HAS_TORCH and torch.cuda.is_available():
        has_gpu = True
        gpu_name = torch.cuda.get_device_name(0)
        try:
            gpu_mem = torch.cuda.get_device_properties(0).total_memory / (1024 ** 3)
        except Exception:
            gpu_mem = None

    return SystemInfo(
        cpu_count=cpu_count,
        logical_cores=logical,
        memory_gb=round(mem.total / (1024 ** 3), 1),
        available_memory_gb=round(mem.available / (1024 ** 3), 1),
        has_gpu=has_gpu,
        gpu_name=gpu_name,
        gpu_memory_gb=round(gpu_mem, 1) if gpu_mem else None,
    )


def recommend_synthesis_counts(info: SystemInfo) -> Tuple[int, int, int, int]:
    """
    根据性能推荐合成数量范围
    返回: (最小建议, 默认, 推荐上限, 最大安全值)
    """
    mem = info.available_memory_gb
    cores = info.logical_cores

    if mem < 4:
        return 100, 300, 800, 1500
    elif mem < 8:
        return 300, 1000, 3000, 5000
    elif mem < 16:
        return 500, 2000, 8000, 15000
    else:
        # 高配
        base = 3000 + cores * 200
        return 1000, base, base * 3, base * 5


def recommend_workers(info: SystemInfo, task: str = "synthesis") -> int:
    """推荐并发数"""
    cores = info.logical_cores
    if task == "synthesis":
        # 图片合成主要吃 CPU + 内存
        return max(1, min(cores - 1, 8))
    elif task == "train":
        if info.has_gpu:
            return 1  # 训练通常单进程 + GPU
        return max(1, min(cores // 2, 4))
    else:
        return max(1, cores // 2)


def get_performance_summary() -> str:
    info = get_system_info()
    lines = [
        f"操作系统: {info.platform}",
        f"物理核心: {info.cpu_count}  逻辑核心: {info.logical_cores}",
        f"总内存: {info.memory_gb} GB  可用: {info.available_memory_gb} GB",
    ]
    if info.has_gpu:
        lines.append(f"GPU: {info.gpu_name} ({info.gpu_memory_gb} GB)")
    else:
        lines.append("GPU: 未检测到 CUDA")
    min_c, default_c, rec_c, max_c = recommend_synthesis_counts(info)
    lines.append(f"推荐合成数量范围: {min_c} ~ {max_c}（默认 {default_c}）")
    return "\n".join(lines)


if __name__ == "__main__":
    print(get_performance_summary())
