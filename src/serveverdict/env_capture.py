from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class EnvCaptureResult:
    gpu_name: str
    vram_mb: int
    driver_version: Optional[str]
    cuda_version: Optional[str]
    git_commit: str
    pip_freeze_hash: str
    model_revision: Optional[str]
    server_command: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gpu_name": self.gpu_name,
            "vram_mb": self.vram_mb,
            "driver_version": self.driver_version,
            "cuda_version": self.cuda_version,
            "git_commit": self.git_commit,
            "pip_freeze_hash": self.pip_freeze_hash,
            "model_revision": self.model_revision,
            "server_command": self.server_command,
        }


def get_git_commit() -> str:
    if not shutil.which("git"):
        return "unknown_no_git"
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown_git_error"


def get_pip_freeze_hash() -> str:
    try:
        res = subprocess.run(
            ["pip", "freeze"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10.0,
        )
        lines = sorted(res.stdout.strip().splitlines())
        canonical = "\n".join(lines).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()
    except Exception:
        return "unknown_pip_freeze_error"


def get_gpu_info() -> Dict[str, Any]:
    if not shutil.which("nvidia-smi"):
        return {
            "gpu_name": "CPU/None",
            "vram_mb": 0,
            "driver_version": None,
            "cuda_version": None,
        }
    try:
        query = "name,memory.total,driver_version"
        res = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        line = res.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in line.split(",")]
        name = parts[0]
        vram = int(float(parts[1]))
        driver = parts[2] if len(parts) > 2 else None

        cuda_ver = None
        res_cuda = subprocess.run(
            ["nvidia-smi"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        for token in res_cuda.stdout.split():
            if token.startswith("CUDA"):
                continue
        # Extract CUDA Version pattern if present
        for line_c in res_cuda.stdout.splitlines():
            if "CUDA Version:" in line_c:
                cuda_ver = line_c.split("CUDA Version:")[1].strip().split()[0]
                break

        return {
            "gpu_name": name,
            "vram_mb": vram,
            "driver_version": driver,
            "cuda_version": cuda_ver,
        }
    except Exception:
        return {
            "gpu_name": "GPU_Query_Error",
            "vram_mb": 0,
            "driver_version": None,
            "cuda_version": None,
        }


def capture_environment(
    server_command: Optional[str] = None,
    model_revision: Optional[str] = None,
) -> EnvCaptureResult:
    gpu = get_gpu_info()
    return EnvCaptureResult(
        gpu_name=gpu["gpu_name"],
        vram_mb=gpu["vram_mb"],
        driver_version=gpu["driver_version"],
        cuda_version=gpu["cuda_version"],
        git_commit=get_git_commit(),
        pip_freeze_hash=get_pip_freeze_hash(),
        model_revision=model_revision,
        server_command=server_command,
    )
