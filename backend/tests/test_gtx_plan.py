"""FragForge: Whisper setup on NVIDIA GTX cards (Windows 11, 16 GB RAM). Pascal (GTX 10xx) has
no fast FP16, so it runs int8; Turing GTX 16xx keeps FP16. Fake hardware, no GPU needed."""

from __future__ import annotations

import pytest


def _hw(name: str, vram_mb: int, cap: str | None):
    from sharkyclips.hardware import GPUInfo, HardwareInfo

    return HardwareInfo("Windows", "11", "AMD64", "3.11", "CPU", 6, 12, 16.0, 9.0,
                        nvidia_gpus=[GPUInfo(0, name, vram_mb, compute_cap=cap)])


@pytest.mark.parametrize("name,vram,cap,model,compute", [
    ("NVIDIA GeForce GTX 1060 6GB", 6144, "6.1", "large-v3-turbo", "int8_float32"),  # Pascal: no fast FP16
    ("NVIDIA GeForce GTX 1050 Ti", 4096, "6.1", "large-v3-turbo", "int8_float32"),
    ("NVIDIA GeForce GTX 1060 3GB", 3072, "6.1", "medium", "int8_float32"),
    ("NVIDIA GeForce GTX 1660 SUPER", 6144, "7.5", "large-v3-turbo", "float16"),  # Turing: FP16 is fine
    ("NVIDIA GeForce GTX 1650", 4096, "7.5", "large-v3-turbo", "int8_float16"),
    ("Old driver, unknown compute", 6144, None, "large-v3-turbo", "float16"),
])
def test_whisper_plan_on_gtx_cards(name, vram, cap, model, compute):
    from sharkyclips import transcribe
    from sharkyclips.hardware import choose_plan

    hw = _hw(name, vram, cap)
    plan = choose_plan(hw)
    assert plan.device == "cuda" and plan.model == model and plan.compute_type == compute
    chain = transcribe.fallback_chain(plan, hw)
    assert chain[-1].device == "cpu"  # always ends on the CPU
    if compute == "int8_float32":
        assert all(p.compute_type == "int8_float32" for p in chain if p.device == "cuda")
