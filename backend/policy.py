import json
from pathlib import Path

POLICY_FILE = Path("policy.json")

DEFAULT_POLICY = {
    "min_payment_days": 15,  # payment deadlines shorter than this are flagged
    "require_confidentiality": True,
    "require_termination": True,
}


def load_policy() -> dict:
    if POLICY_FILE.exists():
        try:
            saved = json.loads(POLICY_FILE.read_text())
            return {**DEFAULT_POLICY, **saved}
        except json.JSONDecodeError:
            pass
    return dict(DEFAULT_POLICY)


def save_policy(policy: dict) -> dict:
    POLICY_FILE.write_text(json.dumps(policy, indent=2))
    return policy