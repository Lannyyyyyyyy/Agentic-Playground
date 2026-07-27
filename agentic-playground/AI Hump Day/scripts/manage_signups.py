#!/usr/bin/env python3
"""
manage_signups.py — read / claim / open / extend the AI Hump Day signup list.

Schema v2: each slot can have 0+ presenters. Claiming an already-scheduled
slot ADDS the new presenter as a co-presenter (<USER>'s call: "give them both").

Subcommands:
  list                     Show all signups (sorted by date asc)
  next                     Show only future sessions (incl. today's)
  claim <date|session#>    Add a presenter to a slot. If the slot already
                           has a presenter, the new one joins as co-presenter.
  unclaim <date|session#> --ldap LDAP   Remove one presenter; slot reopens
                                         only when the last presenter leaves.
  done <date|session#>     Mark a slot as presented (post-meeting)
  extend [N]               Add N weeks of empty "open" slots at the end (default 4)
  migrate                  One-time migration from v1 schema (presenter str → presenters list)

Examples:
  python3 scripts/manage_signups.py list
  python3 scripts/manage_signups.py claim 2026-05-20 \\
      --presenter "<REDACTED>" --ldap janani --topic "Concierge launch retro" \\
      --role "Director · CGCS CX Analytics"
  python3 scripts/manage_signups.py claim 2 \\
      --presenter "<REDACTED>" --ldap rchen --topic "(joining <REDACTED>)" --role "Manager 2, DS"
  python3 scripts/manage_signups.py done 2026-05-13 --recap https://...
  python3 scripts/manage_signups.py unclaim 2 --ldap rchen
  python3 scripts/manage_signups.py extend 8
"""

import argparse
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SIGNUPS = PROJECT_ROOT / "signups" / "signups.json"


def load():
    return json.loads(SIGNUPS.read_text())


def save(data):
    SIGNUPS.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")


def find_entry(data, key):
    try:
        num = int(key)
        for e in data["signups"]:
            if e["session_number"] == num:
                return e
    except ValueError:
        pass
    for e in data["signups"]:
        if e["date"] == key:
            return e
    return None


def presenter_names(entry):
    """Render presenter list as a human-friendly string."""
    pres = entry.get("presenters") or []
    if not pres:
        return None
    names = [p.get("name", "?") for p in pres]
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} & {names[1]}"
    return ", ".join(names[:-1]) + f", & {names[-1]}"


def cmd_list(data, args):
    rows = sorted(data["signups"], key=lambda e: e["date"])
    print(f"{'Date':12} {'#':>3} {'Status':10} {'Presenter(s)':32} Topic")
    print("─" * 116)
    for e in rows:
        pres = presenter_names(e) or "—"
        topic = (e.get("topic") or "")[:55]
        print(f"{e['date']:12} {e['session_number']:>3} {e['status']:10} {pres:32} {topic}")


def cmd_next(data, args):
    today = date.today().isoformat()
    upcoming = [e for e in data["signups"] if e["date"] >= today]
    upcoming.sort(key=lambda e: e["date"])
    if not upcoming:
        print("No upcoming sessions. Run `extend` to add more slots.")
        return
    print(f"{'Date':12} {'#':>3} {'Status':10} {'Presenter(s)':32} Topic")
    print("─" * 116)
    for e in upcoming:
        pres = presenter_names(e) or "OPEN — claim me!"
        topic = (e.get("topic") or "")[:55]
        print(f"{e['date']:12} {e['session_number']:>3} {e['status']:10} {pres:32} {topic}")


def cmd_claim(data, args):
    e = find_entry(data, args.key)
    if not e:
        print(f"❌ no slot matching {args.key!r}")
        sys.exit(1)

    e.setdefault("presenters", [])
    # Idempotency: if this LDAP already claimed, just update their fields
    existing = next((p for p in e["presenters"] if p.get("ldap") == args.ldap), None)
    if existing:
        existing["name"] = args.presenter
        if args.role:
            existing["role"] = args.role
        action = "updated"
    else:
        new_presenter = {"name": args.presenter, "ldap": args.ldap}
        if args.role:
            new_presenter["role"] = args.role
        e["presenters"].append(new_presenter)
        action = "joined" if len(e["presenters"]) > 1 else "claimed"

    # Topic: if blank or first claim, set it; otherwise append "(+ {topic})"
    if args.topic:
        if not e.get("topic"):
            e["topic"] = args.topic
        elif args.topic.strip() not in (e["topic"] or ""):
            e["topic"] = f"{e['topic']} · {args.topic}"

    if args.slack_thread:
        e["slack_thread"] = args.slack_thread

    e["status"] = "scheduled"
    e["signup_date"] = date.today().isoformat()
    save(data)

    co = ""
    if action == "joined":
        co = f" (now co-presenting with {len(e['presenters']) - 1} other{'s' if len(e['presenters']) > 2 else ''})"
    print(f"✅ {e['date']} (session {e['session_number']}) → {action} by {args.presenter}{co}")
    print(f"   Topic: {e.get('topic')}")
    if action == "joined":
        all_names = [p["name"] for p in e["presenters"]]
        print(f"   Presenters: {', '.join(all_names)}")


def cmd_unclaim(data, args):
    e = find_entry(data, args.key)
    if not e:
        print(f"❌ no slot matching {args.key!r}")
        sys.exit(1)
    pres = e.get("presenters") or []
    before = len(pres)
    e["presenters"] = [p for p in pres if p.get("ldap") != args.ldap]
    after = len(e["presenters"])
    if after == before:
        print(f"⚠️  no presenter with ldap={args.ldap} on {e['date']}; nothing changed")
        return
    if after == 0:
        # Last one out — reset the slot
        e["topic"] = None
        e["status"] = "open"
        e["signup_date"] = None
        print(f"↩  {e['date']} (session {e['session_number']}) → fully reopened")
    else:
        names = [p["name"] for p in e["presenters"]]
        print(f"↩  Removed {args.ldap} from {e['date']}; remaining: {', '.join(names)}")
    save(data)


def cmd_done(data, args):
    e = find_entry(data, args.key)
    if not e:
        print(f"❌ no slot matching {args.key!r}")
        sys.exit(1)
    e["status"] = "presented"
    if args.recap:
        e["recap_link"] = args.recap
    save(data)
    print(f"🎉 {e['date']} (session {e['session_number']}) → presented")


def cmd_extend(data, args):
    n = args.count
    if not data["signups"]:
        today = date.today()
        latest_dt = today + timedelta(days=(2 - today.weekday()) % 7)
        next_num = 1
    else:
        last = max(data["signups"], key=lambda e: e["date"])
        latest_dt = datetime.fromisoformat(last["date"]).date()
        next_num = last["session_number"] + 1
    added = 0
    cur_dt = latest_dt
    for _ in range(n):
        cur_dt = cur_dt + timedelta(days=7)
        if any(s["date"] == cur_dt.isoformat() for s in data["signups"]):
            continue
        data["signups"].append({
            "session_number": next_num,
            "date": cur_dt.isoformat(),
            "presenters": [],
            "topic": None,
            "status": "open",
            "signup_date": None,
            "slack_thread": None,
            "recap_link": None,
        })
        next_num += 1
        added += 1
    save(data)
    print(f"➕ Added {added} open slots ending {cur_dt.isoformat()} (session #{next_num - 1})")


def cmd_migrate(data, args):
    """Migrate v1 schema (presenter:str + ldap:str + role:str) → v2 (presenters:list)."""
    migrated = 0
    for e in data["signups"]:
        if "presenters" in e and isinstance(e["presenters"], list):
            continue
        old_name = e.pop("presenter", None)
        old_ldap = e.pop("ldap", None)
        old_role = e.pop("role", None)
        if old_name:
            e["presenters"] = [{
                "name": old_name,
                "ldap": old_ldap or "",
                "role": old_role or "",
            }]
            migrated += 1
        else:
            e["presenters"] = []
    data["schema_version"] = 2
    save(data)
    print(f"✅ Migrated {migrated} entries to schema v2")


def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list")
    sub.add_parser("next")

    claim = sub.add_parser("claim")
    claim.add_argument("key", help="date YYYY-MM-DD or session number")
    claim.add_argument("--presenter", required=True)
    claim.add_argument("--ldap", required=True)
    claim.add_argument("--topic", default="")
    claim.add_argument("--role", default=None)
    claim.add_argument("--slack-thread", default=None)

    unclaim = sub.add_parser("unclaim")
    unclaim.add_argument("key")
    unclaim.add_argument("--ldap", required=True)

    done = sub.add_parser("done")
    done.add_argument("key")
    done.add_argument("--recap", default=None)

    extend = sub.add_parser("extend")
    extend.add_argument("count", nargs="?", type=int, default=4)

    sub.add_parser("migrate")

    args = p.parse_args()
    data = load()

    handlers = {
        "list": cmd_list,
        "next": cmd_next,
        "claim": cmd_claim,
        "unclaim": cmd_unclaim,
        "done": cmd_done,
        "extend": cmd_extend,
        "migrate": cmd_migrate,
    }
    handlers[args.cmd](data, args)


if __name__ == "__main__":
    main()
