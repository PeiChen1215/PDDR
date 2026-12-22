"""MVP pipeline skeleton."""
from __future__ import annotations

from .config import load_config
from .generator import generate
from .detector import detect
from .predictor import predict


def run_mvp(task: str) -> dict:
    """Run one task end-to-end once the modules are implemented."""
    cfg = load_config()
    hypotheses = predict(task, cfg)
    code = generate(task, hypotheses=None, cfg=cfg)
    evidence = detect(code, cfg)
    return {
        "task": task,
        "hypotheses": [h.to_dict() for h in hypotheses],
        "code": code,
        "evidence": [e.to_dict() for e in evidence],
    }


if __name__ == "__main__":
    print("PDDR MVP pipeline is a skeleton; implement predictor/generator/detector first.")
