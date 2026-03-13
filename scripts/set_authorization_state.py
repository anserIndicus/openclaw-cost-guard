#!/usr/bin/env python3
import argparse
from datetime import datetime, timezone
from pathlib import Path

VALID = {"allowed", "refused", "undeclared"}


def write_state(path: Path, state: str, notes: str = ""):
    if state not in VALID:
        raise ValueError(f"invalid state: {state}")
    ts = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    content = (
        "# authorization state\n\n"
        f"state: {state}\n"
        f"updated_at: {ts}\n"
        f"notes: {notes.strip() or 'none'}\n"
    )
    path.write_text(content, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description="Set low-risk automation permission state.")
    ap.add_argument("state", choices=sorted(VALID))
    ap.add_argument("--path", required=True, help="Path to authorization-state.md")
    ap.add_argument("--notes", default="")
    args = ap.parse_args()
    p = Path(args.path)
    p.parent.mkdir(parents=True, exist_ok=True)
    write_state(p, args.state, args.notes)
    print(f"updated {p} -> {args.state}")


if __name__ == "__main__":
    main()
