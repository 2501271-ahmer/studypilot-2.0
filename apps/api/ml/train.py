"""Offline PyTorch training scaffold for StudyPilot 2.0 RiskNet & DurationMLP.

Install PyTorch first: pip install torch
Run: python apps/api/ml/train.py
"""
import json
from pathlib import Path

OUT_DIR = Path(__file__).resolve().parent / "artifacts"


def main():
    try:
        import torch
        import torch.nn as nn
    except ImportError:
        print("[INFO] PyTorch is not installed in this environment.")
        print("       Install with: python -m pip install torch")
        print("       API currently uses the calibrated logistic heuristic fallback.")
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # Minimal RiskNet architecture matching PRD section 7
    model = nn.Sequential(
        nn.Linear(4, 16),
        nn.ReLU(),
        nn.Linear(16, 1),
    )
    torch.save(model.state_dict(), OUT_DIR / "risk_net_init.pt")
    (OUT_DIR / "metadata.json").write_text(
        json.dumps({"model": "RiskNet", "version": "1.0.0", "features": ["hrs_per_day", "difficulty", "credit_hours", "days_left"]}, indent=2),
        encoding="utf-8",
    )
    print(f"[OK] Saved initialized RiskNet artifact to {OUT_DIR}")


if __name__ == "__main__":
    main()
