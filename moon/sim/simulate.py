#!/usr/bin/env python3
"""Scenario simulator for moon/moonwatch.py + the unit's date logic.

Run:  python3 -I moon/sim/simulate.py .   (from the repo root)
Scenarios are in moon/sim/scenarios.py. A ⚠️/❌ where no source reported
anything and nobody answered on Telegram is expected (nobody could know).

Runs the REAL moonwatch.main() under a simulated clock, simulated GitHub
schedule (cron starts, one-running/one-pending concurrency, 350-minute
timeout), simulated sources and a simulated owner on Telegram. Then feeds the
resulting moon.json into the unit's REAL moon_override_for() to show what a UK
unit would do (dates, suhoor, announcement plays).
"""
import ast, json, os, sys, tempfile, types
from datetime import date, datetime, timedelta, timezone

REPO = sys.argv[1]
sys.path.insert(0, os.path.join(REPO, "moon"))
import moonwatch as mw  # noqa: E402

UTC = timezone.utc
CLOCK = {"t": None}


class Killed(Exception):
    pass


class FakeDT(datetime):
    @classmethod
    def now(cls, tz=None):
        t = CLOCK["t"]
        return t if tz else t.replace(tzinfo=None)


RUN = {"start": None, "limit": None}


def _advance(sec):
    CLOCK["t"] += timedelta(seconds=sec)
    if CLOCK["t"] > RUN["limit"]:
        raise Killed()


fake_time = types.SimpleNamespace(sleep=_advance, monotonic=lambda: CLOCK["t"].timestamp())
mw.datetime = FakeDT
mw.time = fake_time


# ------------------------------------------------------------------ scenario plumbing
class Scenario:
    def __init__(self, name, saudi29, target, outcome_seen, aladhan_offset=0, posts=(), x=False,
                 tg_secrets=True, owner=(), crons=("13:17", "15:37", "19:47", "23:47", "03:47", "07:47"),
                 dropped=(), delays=None, days=3, all_down=False, initial=None):
        self.__dict__.update(locals())


def hijri_factory(sc):
    """AlAdhan's answer: its day number for the Saudi 29th is 29 + aladhan_offset."""
    watch_month = {9: 8, 10: 9, 12: 11}[sc.target]

    def hijri_for(d):
        n = (d - sc.saudi29).days + 29 + sc.aladhan_offset
        if n < 1:
            return (n + 29, watch_month - 1, 1448)
        if n > 30:
            return (n - 30, watch_month + 1, 1448)
        return (n, watch_month, 1448)
    return hijri_for


def fetchers(sc):
    def avail(kind):
        def f(watch_day):
            if sc.all_down:
                return []
            out = []
            for p in sc.posts:
                if p["kind"] != kind or p["t"] > CLOCK["t"]:
                    continue
                if kind == "gnews":
                    if p["t"].date() not in (watch_day, watch_day + timedelta(days=1)):
                        continue
                elif not mw._in_window(p["t"], watch_day):
                    continue
                out.append({"source": kind, "outlet": p["outlet"], "trusted": p["trusted"], "text": p["text"], "url": ""})
            return out
        return f
    x = avail("x") if sc.x else (lambda d: [])
    tg = avail("tg")
    rss, gn = avail("rss"), avail("gnews")
    return x, tg, (lambda d: rss(d) + gn(d))


# ------------------------------------------------------------------ fake Telegram + owner
class FakeTelegram:
    def __init__(self, sc, log):
        self.sc, self.log, self.updates, self.next_id, self.sent = sc, log, [], 1, []
        self.next_msg = 100
        self.pending_owner = sorted(sc.owner, key=lambda o: o[0])   # (utc datetime, answer)

    def _release_owner(self):
        while self.pending_owner and self.pending_owner[0][0] <= CLOCK["t"]:
            when, ans = self.pending_owner.pop(0)
            last = next((m for m in reversed(self.sent) if m.get("reply_markup")), None)
            if not last:
                self.log.append(f"{when:%d %b %H:%M} OWNER wanted to tap '{ans}' but has no message with buttons")
                continue
            key = last["reply_markup"]["inline_keyboard"][0][0]["callback_data"].split("|")[1]
            self.updates.append({"update_id": self.next_id, "callback_query": {
                "id": str(self.next_id), "data": f"mw|{key}|{ans}",
                "message": {"date": last["date"], "message_id": last["message_id"], "chat": {"id": 555}}}})
            self.log.append(f"{when:%d %b %H:%M} OWNER taps '{ans}' (on the {key} message)")
            self.next_id += 1

    def __call__(self, method, payload, timeout=70):
        if not self.sc.tg_secrets:
            return None
        if method == "sendMessage":
            self.next_msg += 1
            m = dict(payload, date=int(CLOCK["t"].timestamp()), message_id=self.next_msg)
            self.sent.append(m)
            first = payload["text"].split("\n")[0]
            self.log.append(f"{CLOCK['t']:%d %b %H:%M} TELEGRAM → owner: {first}" +
                            ("  [buttons]" if payload.get("reply_markup") else ""))
            return {"ok": True, "result": {"date": m["date"], "message_id": m["message_id"]}}
        if method == "getUpdates":
            off = payload.get("offset", 0)
            if off:                                   # Telegram forgets confirmed updates
                self.updates = [u for u in self.updates if u["update_id"] >= off]
            wait = payload.get("timeout", 0)
            end = CLOCK["t"] + timedelta(seconds=wait)
            while True:
                self._release_owner()
                got = [u for u in self.updates if u["update_id"] >= off]
                if got or CLOCK["t"] >= end:
                    return {"ok": True, "result": got}
                nxt = self.pending_owner[0][0] if self.pending_owner else end
                _advance(max(1, min((end - CLOCK["t"]).total_seconds(), (nxt - CLOCK["t"]).total_seconds())))
        return {"ok": True}


# ------------------------------------------------------------------ GitHub schedule
def run_schedule(sc):
    log, commits = [], []
    tmp = tempfile.mkdtemp()
    mw.MOON_FILE = os.path.join(tmp, "moon.json")
    with open(mw.MOON_FILE, "w") as f:
        json.dump({"schema": 1, "months": dict(sc.initial or {})}, f)
    os.environ["MOONWATCH_NO_PUSH"] = "1"
    os.environ["TELEGRAM_CHAT_ID"] = "555"
    os.environ["TELEGRAM_BOT_TOKEN"] = "x"
    os.environ.pop("MOONWATCH_NO_TELEGRAM", None)
    mw.hijri_for = hijri_factory(sc)
    mw.fetch_x, mw.fetch_telegram, mw.fetch_news = fetchers(sc)
    tg = FakeTelegram(sc, log)
    mw._tg = tg
    real_save = mw.save_and_push

    def save(state, message):
        real_save(state, message)
        commits.append((CLOCK["t"], message, json.loads(json.dumps(state))))
        log.append(f"{CLOCK['t']:%d %b %H:%M} COMMIT  {message}")
    mw.save_and_push = save

    starts = []
    first = sc.saudi29 - timedelta(days=1)
    for k in range(sc.days):
        d = first + timedelta(days=k)
        for c in sc.crons:
            h, m = map(int, c.split(":"))
            t = datetime(d.year, d.month, d.day, h, m, tzinfo=UTC)
            if (d, c) in sc.dropped:
                continue
            t += timedelta(minutes=(sc.delays or {}).get((d, c), 0))
            starts.append(t)
    starts.sort()
    emails = 0
    free_at = None
    pending = None

    def run(run_t):
        nonlocal emails, free_at
        CLOCK["t"] = run_t
        RUN["start"], RUN["limit"] = run_t, run_t + timedelta(minutes=350)
        mw.RUN_STARTED = fake_time.monotonic()
        mw._x_since.clear()
        try:
            rc = mw.main()
            verdict = f"exit {rc}"
        except Killed:
            rc, verdict = 1, "KILLED by GitHub's 350-minute limit (failure email)"
        except Exception as e:
            rc, verdict = 1, f"CRASH {type(e).__name__}: {e}"
        if not (rc == 0 and CLOCK["t"] - run_t < timedelta(minutes=2)):
            log.append(f"{run_t:%d %b %H:%M}→{CLOCK['t']:%d %b %H:%M} run {verdict}")
        emails += bool(rc)
        free_at = CLOCK["t"]

    for st in starts:
        while pending and free_at <= st:
            p, pending = pending, None
            run(max(p, free_at))
        if free_at and st < free_at:
            if pending:
                log.append(f"{pending:%d %b %H:%M} queued start dropped (a newer one replaced it)")
            pending = st
            continue
        run(st)
    while pending:
        p, pending = pending, None
        run(max(p, free_at))
    state = json.load(open(mw.MOON_FILE))
    return log, commits, state, emails


# ------------------------------------------------------------------ unit side (real code)
def unit_override(app_src):
    ns = {"date": date, "timedelta": timedelta, "Optional": __import__("typing").Optional}
    for n in ast.parse(app_src).body:
        if isinstance(n, ast.FunctionDef) and n.name == "moon_override_for":
            exec(compile(ast.Module([n], []), "app.py", "exec"), ns)
    return ns


def unit_view(ns, state, sc, commits):
    """Which entry a unit holds at local midnight of each day, and the result."""
    MONTHS = {8: "Sha'ban", 9: "Ramadan", 10: "Shawwal", 11: "Dhul Qa'dah", 12: "Dhul Hijjah"}
    lines = []
    for k in range(0, 4):
        d = sc.saudi29 + timedelta(days=k)
        # state the unit has at 00:01 local (UK ≈ UTC) — last commit before then (+10 min poll)
        cutoff = datetime(d.year, d.month, d.day, 0, 0, tzinfo=UTC) - timedelta(minutes=10)
        held = {"schema": 1, "months": {}}
        for t, _, st in commits:
            if t <= cutoff:
                held = st
        months = {}
        for key, e in held["months"].items():
            y, m = key.split("-")
            months[key] = {"start": date.fromisoformat(e["start"]), "month": int(m), "year": int(y),
                           "seen": e["seen"], "watch_evening": e.get("watch_evening"), "basis": e.get("basis", "")}
        ns["_moon_months"] = months
        h = ns["moon_override_for"](d)
        desc = f"{h['day']} {MONTHS.get(h['month'], h['month'])}" if h else "calendar (no announcement)"
        extra = ""
        if h and h["month"] == 9:
            extra = "  suhoor"
        if h and h["month"] == 10 and h["day"] == 1:
            extra = "  EID AL-FITR (takbeeraat)"
        if h and h["month"] == 12 and h["day"] in (9, 10):
            extra = "  Arafah" if h["day"] == 9 else "  EID AL-ADHA"
        lines.append(f"{d:%a %d %b}: {desc}{extra}")
    return lines


def truth(sc):
    start = sc.saudi29 + timedelta(days=1 if sc.outcome_seen else 2)
    return start


def report(sc, app_ns):
    log, commits, state, emails = run_schedule(sc)
    key = f"1448-{sc.target:02d}"
    got = state["months"].get(key)
    want = truth(sc)
    ok = got and got["start"] == want.isoformat()
    print("=" * 100)
    print(f"{sc.name}")
    print(f"  Reality: Saudi 29th = {sc.saudi29:%a %d %b}, crescent {'SEEN' if sc.outcome_seen else 'NOT seen'} "
          f"→ {mw.MONTH_NAME[sc.target]} begins {want:%a %d %b}")
    for l in log:
        print("   ", l)
    print(f"  Final moon.json: " + (f"start {got['start']} ({'seen' if got['seen'] else 'not seen'}; {got.get('basis')})" if got else "nothing"))
    print(f"  Failure emails from GitHub: {emails}")
    print("  UK unit at 00:01 each day:  " + " | ".join(unit_view(app_ns, state, sc, commits)))
    plays = []
    prev = None
    for t, msg, st in commits:
        e = st["months"].get(key)
        if not e or str(e.get("basis", "")).startswith("default"):
            prev = e and (e["start"], e["seen"], e.get("basis"))
            continue
        sig = (e["start"], e["seen"], e.get("basis"))
        if sig[:2] != (prev or (None, None, None))[:2] or (prev and str(prev[2]).startswith("default")):
            recv = t + timedelta(minutes=10)
            if recv.date().isoformat() == e["watch_evening"]:
                plays.append(f"{recv:%a %H:%M} '{'seen' if e['seen'] else 'not seen'}' (then before Maghrib/Isha)")
            else:
                plays.append(f"{recv:%a %H:%M} — silent (arrived after the evening)")
        prev = sig
    print("  UK unit spoken announcement: " + ("; ".join(plays) if plays else "none"))
    print(f"  OUTCOME: {'✅ correct' if ok else '❌ WRONG' if got else '⚠️ no result'}")
    return bool(ok)


# ------------------------------------------------------------------ the posts
def at(d, hm, days=0):
    h, m = map(int, hm.split(":"))
    return datetime(d.year, d.month, d.day, h, m, tzinfo=UTC) + timedelta(days=days)


def P(kind, t, text, outlet=None, trusted=None):
    trusted = kind in ("x", "tg") if trusted is None else trusted
    return {"kind": kind, "t": t, "text": text, "outlet": outlet or ("@HaramainInfo" if trusted else "Arab News"),
            "trusted": trusted}


if __name__ == "__main__":
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import scenarios
    app_ns = unit_override(open(os.path.join(REPO, "app.py")).read())
    results = [(sc.name, report(sc, app_ns)) for sc in scenarios.build(P, at, Scenario)]
    print("=" * 100)
    for n, ok in results:
        print(("✅ " if ok else "❌ ") + n)
