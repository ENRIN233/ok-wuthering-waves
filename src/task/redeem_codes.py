"""Redemption codes entered by the player plus the per-account record.

Kept free of task imports so config.py / the task form can use it safely.
The player types one or more codes separated by spaces in the RedeemCodeTask
config field; no hard-coded codes and no expiry check.
"""
import json
from pathlib import Path

RECORD_FILE = Path('configs') / 'redeem_code_record.json'

# The game server rate-limits consecutive redemptions: firing codes back-to-back
# succeeds only for the first one and the rest are silently rejected. Wait between codes.
REDEEM_COOLDOWN_SECONDS = 3.0


def parse_codes(raw):
    """Parse a player-entered string into a clean list of codes.

    Codes may be separated by spaces, newlines, commas or Chinese commas;
    duplicates are removed while keeping order, and casing is preserved.
    """
    if not isinstance(raw, str):
        return []
    parts = raw.replace('\n', ' ').replace('\r', ' ').replace(',', ' ').replace('，', ' ').split()
    seen = set()
    codes = []
    for part in parts:
        code = part.strip()
        if code and code.upper() not in seen:
            seen.add(code.upper())
            codes.append(code)
    return codes


def wait_before_code(index):
    """True when a cooldown is needed before redeeming ``index`` (0-based)."""
    return index > 0


def load_records(path=None):
    try:
        return json.loads(Path(path or RECORD_FILE).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def is_recorded(uid, codes, path=None):
    """True when every one of ``codes`` was already redeemed for this account (UID)."""
    return set(codes) <= set(load_records(path).get(uid, []))


def save_record(uid, codes, path=None):
    path = Path(path or RECORD_FILE)
    records = load_records(path)
    records[uid] = sorted(set(records.get(uid, [])) | set(codes))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding='utf-8')
