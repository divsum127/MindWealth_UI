#!/usr/bin/env python3
"""Queue for spaced-out Slack sends (skill: slack-schedule).

This script never posts, schedules or deletes anything on Slack. It plans times,
keeps the ledger, and reads Slack (chat.scheduledMessages.list and
conversations.replies) to see what is already queued or already sent. The send
itself is done by the slack-send Chrome path when `wait` returns.

  plan    --items FILE|- [--at TIME]   propose times, writes nothing to the queue
  commit  PLAN_ID                      queue a shown plan (only after the user's yes)
  list    [--all]                      pending items (--all adds history)
  cancel  ID...                        cancel; other items keep their times
  reserve --at TIME --label TEXT       block a time taken by something outside this queue
  wait    ID                           block until the item is due (run in background)
  claim   ID                           right before sending: GO / WAIT / SKIP
  done    ID                           after the message is seen in Slack
  fail    ID --reason TEXT             send did not happen

--items is JSON: [{"thread": "<slack link or parent ts>", "channel": "C...", "text": "..."}]
TIME is IST: "17:25", "5:25 pm", "2026-12-18 09:10", or "+20m".

Test hooks: SLACK_SCHED_DIR (state dir), SLACK_SCHED_NOW (epoch), SLACK_SCHED_OFFLINE=1.
"""
import argparse
import fcntl
import html
import json
import os
import random
import re
import secrets
import sys
import time
import urllib.parse
import urllib.request
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
DIR = Path(os.environ.get("SLACK_SCHED_DIR", Path.home() / ".slack-mcp" / "schedule"))
LEDGER = DIR / "ledger.json"
ENV_FILE = Path.home() / ".slack-mcp" / "slack.env"
OFFLINE = os.environ.get("SLACK_SCHED_OFFLINE") == "1"

TEAM = "T0CBU5BQG66"
ME = "U0CBN415Y91"
DEFAULT_CHANNEL = "C0CCNMSGCKA"  # #all-mindwealthtransition

BASES = (60, 120, 180)
JITTER = (4, 49)     # seconds added on top of the base gap
MIN_REAL_GAP = 55    # enforced at claim time, against the last message actually sent
STALE_AFTER = 20 * 60
LIVE = ("pending", "sending")


def now() -> int:
    return int(os.environ.get("SLACK_SCHED_NOW") or time.time())


def fmt(ts) -> str:
    return datetime.fromtimestamp(ts, IST).strftime("%a %d %b %I:%M:%S %p IST")


def parse_time(s: str) -> int:
    s = s.strip().lower()
    m = re.fullmatch(r"\+(\d+)\s*m(in)?", s)
    if m:
        return now() + int(m[1]) * 60
    for f in ("%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p", "%Y-%m-%d %I:%M%p"):
        try:
            return int(datetime.strptime(s, f).replace(tzinfo=IST).timestamp())
        except ValueError:
            pass
    today = datetime.fromtimestamp(now(), IST)
    for f in ("%H:%M", "%I:%M %p", "%I:%M%p"):
        try:
            t = datetime.strptime(s, f)
        except ValueError:
            continue
        d = today.replace(hour=t.hour, minute=t.minute, second=0, microsecond=0)
        if d < today - timedelta(hours=12):  # "00:30" asked late at night
            d += timedelta(days=1)
        return int(d.timestamp())
    sys.exit(f"cannot read time: {s!r}")


class SlackError(Exception):
    pass


def _token() -> str:
    for line in ENV_FILE.read_text().splitlines():
        line = line.strip().removeprefix("export ").strip()
        if line.startswith("SLACK_MCP_XOXP_TOKEN="):
            return line.split("=", 1)[1].strip().strip("\"'")
    raise SlackError("token_not_found")


def slack(method: str, **params) -> dict:
    """Read-only Slack call. Errors carry only a code, never request details."""
    assert method in ("chat.scheduledMessages.list", "conversations.replies"), method
    if OFFLINE:
        raise SlackError("offline")
    try:
        req = urllib.request.Request(
            "https://slack.com/api/" + method,
            urllib.parse.urlencode(params).encode(),
            {"Authorization": "Bearer " + _token()},
        )
        with urllib.request.urlopen(req, timeout=20) as r:
            body = json.load(r)
    except SlackError:
        raise
    except Exception as e:
        raise SlackError(type(e).__name__) from None
    if not body.get("ok"):
        raise SlackError(body.get("error", "unknown_error"))
    return body


def slack_scheduled():
    """Messages Slack itself is holding for this token. Returns (items, warning)."""
    out, cursor = [], ""
    try:
        while True:
            b = slack("chat.scheduledMessages.list", limit=100, cursor=cursor)
            out += [
                {"id": m["id"], "at": int(m["post_at"]), "channel": m.get("channel_id", ""),
                 "text": m.get("text", "")}
                for m in b.get("scheduled_messages", [])
            ]
            cursor = b.get("response_metadata", {}).get("next_cursor", "")
            if not cursor:
                return [m for m in out if m["at"] > now()], None
    except SlackError as e:
        return [], f"could not read Slack's scheduled messages ({e}); using the local ledger only"


@contextmanager
def ledger():
    DIR.mkdir(parents=True, exist_ok=True, mode=0o700)
    with open(DIR / ".lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        data = json.loads(LEDGER.read_text()) if LEDGER.exists() else {"items": []}
        yield data
        tmp = LEDGER.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False))
        tmp.replace(LEDGER)


def norm(text: str) -> str:
    return " ".join(html.unescape(text).split())


def parse_thread(item: dict) -> dict:
    t = str(item.get("thread", "")).strip()
    channel = item.get("channel")
    m = re.search(r"/thread/([A-Z0-9]+)-(\d+\.\d+)", t)
    if m:
        channel, ts = m[1], m[2]
    elif "/archives/" in t:
        channel = re.search(r"/archives/([A-Z0-9]+)", t)[1]
        q = re.search(r"thread_ts=(\d+\.\d+)", t)
        p = re.search(r"/p(\d+)(\d{6})", t)
        if not (q or p):
            sys.exit(f"no message ts in link: {t}")
        ts = q[1] if q else f"{p[1]}.{p[2]}"
    elif re.fullmatch(r"\d+\.\d+", t):
        ts = t
    else:
        sys.exit(f"'thread' must be a Slack message link or parent ts, got {t!r}")
    text = item.get("text", "")
    if not text.strip():
        sys.exit("empty 'text'")
    channel = channel or DEFAULT_CHANNEL
    return {"channel": channel, "thread_ts": ts, "text": text,
            "url": f"https://app.slack.com/client/{TEAM}/{channel}/thread/{channel}-{ts}"}


def already_posted(item: dict):
    """ts of an identical reply by Divyanshu posted in the thread after it was queued, else None."""
    cursor = ""
    try:
        while True:
            b = slack("conversations.replies", channel=item["channel"], ts=item["thread_ts"],
                      oldest=str(item["created"]), limit=200, cursor=cursor)
            for m in b.get("messages", []):
                if (m.get("user") == ME and float(m["ts"]) >= item["created"]
                        and norm(m.get("text", "")) == norm(item["text"])):
                    return m["ts"]
            cursor = b.get("response_metadata", {}).get("next_cursor", "")
            if not cursor:
                return None
    except SlackError:
        return None


def reconcile(data: dict):
    """Release slots of items that were sent by hand, and of reservations now in the past."""
    for it in data["items"]:
        if it["status"] not in LIVE:
            continue
        if it["kind"] == "reserve":
            if it["at"] < now():
                it["status"] = "expired"
        elif it["status"] == "pending":
            ts = already_posted(it)
            if ts:
                it.update(status="sent", sent_at=int(float(ts)), note="found already posted in thread")


def gap(rng, avoid=None):
    base = rng.choice([b for b in BASES if b != avoid])
    return base, base + rng.randint(*JITTER)


def off_zero(t: int, rng) -> int:
    return t + rng.randint(3, 9) if t % 60 == 0 else t


def schedule_times(n: int, blocking: list, requested, rng):
    """Times for n new messages. blocking = times of live items + recent sends."""
    notes, times, prev = [], [], None
    end = max(blocking) if blocking else None
    for i in range(n):
        base, g = gap(rng, avoid=prev)
        if i == 0:
            floor = max(now() + g, (end + g) if end is not None else 0)
            if requested is None:
                t = floor
            else:
                t = requested + rng.randint(7, 53)
                if end is not None and t < end + g:
                    t = floor
                    notes.append(f"PUSHED: you asked for {fmt(requested)} but the queue runs to "
                                 f"{fmt(end)}, so the first one moves to {fmt(t)}")
                elif t < now() + 30:
                    t = floor
                    notes.append(f"PUSHED: {fmt(requested)} is already here or past, "
                                 f"so the first one moves to {fmt(t)}")
        else:
            t = times[-1] + g
        t = off_zero(t, rng)
        times.append(t)
        prev = base
    return times, notes


def blocking_times(data: dict, remote: list) -> list:
    out = [m["at"] for m in remote]
    for it in data["items"]:
        if it["status"] == "sending" or (it["status"] == "pending" and it["at"] > now()):
            out.append(it["at"])
        elif it["status"] == "sent" and it.get("sent_at", 0) > now() - 180:
            out.append(it["sent_at"])
    return out


def find(data: dict, item_id: str) -> dict:
    for it in data["items"]:
        if it["id"] == item_id:
            return it
    sys.exit(f"no item {item_id}")


def cmd_plan(a):
    raw = sys.stdin.read() if a.items == "-" else Path(a.items).read_text()
    items = [parse_thread(x) for x in json.loads(raw)]
    if not items:
        sys.exit("no items")
    remote, warn = slack_scheduled()
    requested = parse_time(a.at) if a.at else None
    with ledger() as data:
        reconcile(data)
        times, notes = schedule_times(len(items), blocking_times(data, remote), requested,
                                      random.SystemRandom())
        live = [it for it in data["items"] if it["status"] in LIVE]
    overdue = [it for it in live if it["kind"] == "message" and it["at"] < now()]
    pid = "plan-" + secrets.token_hex(3)
    plan = {"created": now(), "items": [{**it, "at": t} for it, t in zip(items, times)]}
    (DIR / f"{pid}.json").write_text(json.dumps(plan, indent=1, ensure_ascii=False))
    print(f"DRY RUN, nothing queued. now {fmt(now())}")
    print(f"already waiting: {len(live)} in local queue, {len(remote)} scheduled inside Slack")
    if warn:
        print("WARNING:", warn)
    for it in overdue:
        print(f"WARNING: {it['id']} was due {fmt(it['at'])} and never went out; send or cancel it")
    for n in notes:
        print(n)
    last = None
    for i, it in enumerate(plan["items"], 1):
        d = f"  (+{(it['at'] - last) // 60}m {(it['at'] - last) % 60}s)" if last else ""
        print(f"\n--- {i}. {fmt(it['at'])}{d}\nchannel: {it['channel']}   also send to channel: yes")
        print(f"thread:  {it['url']}\ntext:\n{it['text']}")
        last = it["at"]
    print(f"\nafter the user's yes: commit {pid}")


def cmd_commit(a):
    if not re.fullmatch(r"plan-[0-9a-f]+", a.plan_id):
        sys.exit("bad plan id")
    path = DIR / f"{a.plan_id}.json"
    if not path.exists():
        sys.exit(f"no plan {a.plan_id} (already committed?)")
    plan = json.loads(path.read_text())
    remote, warn = slack_scheduled()
    with ledger() as data:
        reconcile(data)
        first = plan["items"][0]["at"]
        newer = [t for t in blocking_times(data, remote) if t > first - MIN_REAL_GAP]
        taken = [it for it in data["items"] if it["status"] in LIVE
                 and it.get("created", 0) >= plan["created"]]
        if first < now() + 15:
            sys.exit("REPLAN: the planned time has passed while waiting. Run plan again and show the new times.")
        if newer and taken:
            sys.exit("REPLAN: something else was queued after this plan was shown. Run plan again and show the new times.")
        if warn:
            print("WARNING:", warn)
        for p in plan["items"]:
            it = {"id": "sq-" + secrets.token_hex(3), "kind": "message", "status": "pending",
                  "created": now(), **p}
            data["items"].append(it)
            print(f"scheduled_message_id {it['id']}  {fmt(it['at'])}  {it['url']}")
    path.unlink()


def cmd_list(a):
    remote, warn = slack_scheduled()
    with ledger() as data:
        reconcile(data)
        items = sorted(data["items"], key=lambda x: x["at"])
    print(f"now {fmt(now())}")
    if warn:
        print("WARNING:", warn)
    shown = 0
    for it in items:
        if it["status"] not in LIVE and not a.all:
            continue
        st = it["status"]
        if st == "pending" and it["at"] < now():
            st = "OVERDUE"
        what = it.get("label") or " ".join(it["text"].split())[:80]
        print(f"{it['id']}  {st:9}  {fmt(it['at'])}  {what}")
        shown += 1
    if not shown:
        print("local queue: nothing pending")
    for m in sorted(remote, key=lambda x: x["at"]):
        print(f"{m['id']}  in-slack   {fmt(m['at'])}  {' '.join(m['text'].split())[:80]}")
    if not remote and not warn:
        print("scheduled inside Slack (visible to this token): none")


def cmd_cancel(a):
    with ledger() as data:
        for i in a.ids:
            it = find(data, i)
            if it["status"] == "pending":
                it["status"] = "cancelled"
                print(f"cancelled {i} (was {fmt(it['at'])}); other times unchanged")
            elif it["status"] == "sending":
                print(f"{i} is being sent right now, not cancelled")
            else:
                print(f"{i} is already {it['status']}, nothing to cancel")


def cmd_reserve(a):
    t = parse_time(a.at)
    if t <= now():
        sys.exit(f"{fmt(t)} is in the past")
    with ledger() as data:
        it = {"id": "sq-" + secrets.token_hex(3), "kind": "reserve", "status": "pending",
              "created": now(), "at": t, "label": a.label}
        data["items"].append(it)
    print(f"reserved {it['id']}  {fmt(t)}  {a.label}")


def cmd_wait(a):
    while True:
        with ledger() as data:
            it = find(data, a.id)
        if it["status"] != "pending":
            print(f"SKIP {a.id}: {it['status']}")
            return
        left = it["at"] - now()
        if left <= 0:
            print(f"DUE {a.id}  planned {fmt(it['at'])}  now {fmt(now())}\nrun: claim {a.id}")
            return
        time.sleep(min(left, 10))


def cmd_claim(a):
    with ledger() as data:
        reconcile(data)
        it = find(data, a.id)
        if it["kind"] != "message":
            sys.exit(f"{a.id} is a reservation")
        if it["status"] != "pending":
            print(f"SKIP {a.id}: {it['status']}. Do not send.")
            return
        late = now() - it["at"]
        if late < 0:
            print(f"WAIT {-late}s: not due until {fmt(it['at'])}")
            return
        if late > STALE_AFTER and not a.late_ok:
            print(f"SKIP {a.id}: {late // 60} min past its time. Ask the user: send now "
                  f"(claim {a.id} --late-ok) or cancel.")
            return
        others = [x for x in data["items"] if x["kind"] == "message" and x["id"] != a.id]
        if any(x["status"] == "sending" for x in others):
            print("WAIT 30s: another queued message is being sent right now")
            return
        ahead = [x for x in others if x["status"] == "pending"
                 and x["at"] < it["at"] and now() - x["at"] <= STALE_AFTER]
        if ahead:
            print(f"WAIT 45s: {min(ahead, key=lambda x: x['at'])['id']} is ahead in the queue and has not gone yet")
            return
        sent = [x["sent_at"] for x in others if x["status"] == "sent"]
        if sent and now() - max(sent) < MIN_REAL_GAP:
            need = MIN_REAL_GAP - (now() - max(sent)) + random.randint(8, 70)
            print(f"WAIT {need}s: the previous message only went out {now() - max(sent)}s ago")
            return
        it["status"] = "sending"
        print(f"GO {a.id}\nthread: {it['url']}\nalso send to channel: TICKED\ntext:\n{it['text']}")


def cmd_done(a):
    with ledger() as data:
        it = find(data, a.id)
        if it["status"] not in LIVE:
            sys.exit(f"{a.id} is {it['status']}")
        it.update(status="sent", sent_at=now())
    print(f"sent {a.id}  {fmt(now())}")


def cmd_fail(a):
    with ledger() as data:
        it = find(data, a.id)
        if it["status"] not in LIVE:
            sys.exit(f"{a.id} is {it['status']}")
        it.update(status="failed", note=a.reason)
    print(f"failed {a.id}: {a.reason}")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("plan"); s.add_argument("--items", required=True); s.add_argument("--at"); s.set_defaults(f=cmd_plan)
    s = sub.add_parser("commit"); s.add_argument("plan_id"); s.set_defaults(f=cmd_commit)
    s = sub.add_parser("list"); s.add_argument("--all", action="store_true"); s.set_defaults(f=cmd_list)
    s = sub.add_parser("cancel"); s.add_argument("ids", nargs="+"); s.set_defaults(f=cmd_cancel)
    s = sub.add_parser("reserve"); s.add_argument("--at", required=True); s.add_argument("--label", required=True); s.set_defaults(f=cmd_reserve)
    s = sub.add_parser("wait"); s.add_argument("id"); s.set_defaults(f=cmd_wait)
    s = sub.add_parser("claim"); s.add_argument("id"); s.add_argument("--late-ok", action="store_true"); s.set_defaults(f=cmd_claim)
    s = sub.add_parser("done"); s.add_argument("id"); s.set_defaults(f=cmd_done)
    s = sub.add_parser("fail"); s.add_argument("id"); s.add_argument("--reason", required=True); s.set_defaults(f=cmd_fail)
    a = p.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
