"""
training.py - Type C learning (model training): RESEARCH ONLY, NOT DEPLOYED.

Since 4 Dec 2026 (Financial Brain 40.0) one real training pipeline exists, as research: tools/fb40_daytrade.py trains a
logistic-regression filter for the ORB pair on six point-in-time SPY/QQQ features, retrained each year on earlier
days only, and stores every version in state/learn/models/ (never overwritten). It entered the competition as a
challenger and failed (lesson L-011), so no bot uses a trained model. The bots remain fixed, written rules; writing
lessons to notes or JSON (Type A) and testing challenger rules (Type B) does not change any model's weights.

What a real Type C would need before it could be switched on (each one a separate, owner-approved step):
    1. a fixed feature set computed point-in-time (no value published after the decision time)
    2. labels from the journal's outcomes, with the leakage rules of evaluate.py (purge, embargo, sealed holdout)
    3. a versioned model store; a trained model enters only as a challenger version (core.add_version), never live
    4. the same champion/challenger criteria and independent risk review as any rule change
    5. the owner's approval before any trained model reaches the paper bots
"""
from __future__ import annotations

STATUS = "RESEARCH ONLY (not deployed)"
REASON = ("the one trained model (state/learn/models/orb-pair-regime-filter_v1.json) failed its out-of-sample test (L-011); "
          "the bots run fixed rules")


def available() -> bool:
    return False


def train(*_args, **_kwargs):
    raise NotImplementedError(f"Type C model training is {STATUS}: {REASON}")
