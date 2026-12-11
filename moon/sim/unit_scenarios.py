#!/usr/bin/env python3
"""Every evening scenario for the unit's moon announcement, run through the REAL
code in app.py (loaded function by function) on a simulated clock and scheduler.

The day is real: adhans with their dua and (on Eid days) takbeeraat chained after
them, Friday content ending at Maghrib, evening dhikr 30 min after Maghrib, the
end-of-time warnings. Each scenario lists what should happen; the runner checks it
and these rules on every scenario:
  - the announcement never overlaps an adhan, its dua, takbeeraat or twilight;
  - no hourly or pre-adhan repeat between the cut-off and 08:00 (only on-arrival);
  - warnings in the log stay few (no log floods).
Run:  python3 -I moon/sim/unit_scenarios.py      (from the repo root)
"""
import ast
import json
import os
import sys
import tempfile
import threading

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
import volume_policy  # noqa: E402  (the unit's own quiet-hours rules)
from datetime import date, datetime, timedelta
from typing import Optional

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SRC = open(os.path.join(REPO, "app.py"), encoding="utf-8").read()

FUNCS = ("_moon_piece", "_moon_clip_ready", "_moon_real", "_moon_news", "_moon_date_parts", "_moon_sentence",
         "_moon_message", "_moon_pending_read", "_moon_pending_write", "_job_when", "_moon_len", "_moon_windows",
         "_moon_adhan_times", "_moon_plan", "_moon_receipt_wait", "_moon_announce_check", "_moon_pending_today",
         "_moon_schedule_plan", "_moon_retry", "play_moon_slot", "_play_moon_slot", "_moon_text",
         "_moon_clear", "_moon_quiet_silenced", "_moon_adhans_today", "_moon_repeat", "_moon_sig")
CONSTS = ("MOON_PIECES_DIR", "MOON_BUILT", "_MOON_WEEKDAYS", "_MOON_PHRASE", "_MOON_CLOSE", "_moon_last_adhan_at",
          "_MOON_CUTOFF", "_MOON_SPACING", "_MOON_DAY_FROM", "_MOON_OTHER_AUDIO", "_MOON_BEFORE_PAD", "_MOON_STEM", "_MOON_WHEN", "_MOON_DATE_GAP")
LEN = {"adhan": 213, "fajr_adhan": 206, "dua": 21, "takbeeraat": 203, "twilight": 21, "friday_prayer": 1793,
       "asr_warning": 10, "maghrib_warning": 8, "evening": 1581}
CHAIN = ("adhan", "dua", "takbeeraat", "twilight")


class Trig:
    def __init__(self, run_date):
        self.run_date = run_date


class Job:
    def __init__(self, id, when, fn, kw):
        self.id, self.trigger, self.fn, self.kw = id, Trig(when), fn, kw or {}

    @property
    def next_run_time(self):
        return self.trigger.run_date


class World:
    def __init__(self, sc):
        self.sc, self.now, self.jobs = sc, None, {}
        self.sounds, self.moon, self.logs, self.telegram = [], [], [], []
        self.fail_plays = sc.get("no_speakers", 0)
        self.pieces_from = sc.get("pieces_from")          # datetime pieces become available (None = always)
        tmp = tempfile.mkdtemp()
        self.root = os.path.join(tmp, "root")
        os.makedirs(os.path.join(self.root, "audio", "moon_v2", "built"))
        ns = {"os": os, "json": json, "date": date, "datetime": datetime, "timedelta": timedelta, "Optional": Optional,
              "ROOT": self.root, "_MOON_PENDING_FILE": os.path.join(tmp, "pending.json"),
              "_moon_pending_lock": threading.Lock(), "RULES": {"moon_announcement": True},
              "now_local": lambda: self.now, "sched": self, "DateTrigger": Trig,
              "_scheduler_held": lambda: False, "shutdown_event": threading.Event(),
              "_moon_build": self.build, "_ensure_moon_clips": lambda: None,
              "_audio_duration_seconds": self.length, "_audio_len_cache": {},
              "AUDIO": {k: k for k in LEN}, "DUA_AFTER_ADHAN_FILE": "dua",
              "should_play_takbeerat_after_adhan": lambda p, at=None: sc.get("eid_takbeeraat", False) and p in ("Maghrib", "Isha", ""),
              "_play_to_targets": self.play, "_telegram_send": lambda t: self.telegram.append((self.now, t)) or True,
              "_site_label": lambda: "test", "volume_policy": volume_policy,
              "CFG": {"volume_policy": {"quiet_hours": {"start": "22:00", "end": "07:00",
                                                        "silence_all": bool(sc.get("silent_nights"))}}}, "_unit_is_uk": lambda: sc.get("uk", True),
              "_moon_mode": lambda: self.mode, "_moon_months": {}, "_moon_local": {},
              "log": type("L", (), {k: staticmethod(self._logger(k)) for k in ("info", "warning", "error", "critical", "debug")})}
        for n in ast.parse(SRC).body:
            if isinstance(n, ast.Assign) and any(getattr(t, "id", "") in CONSTS for t in n.targets):
                exec(compile(ast.Module([n], []), "app.py", "exec"), ns)
            if isinstance(n, ast.FunctionDef) and n.name in FUNCS:
                exec(compile(ast.Module([n], []), "app.py", "exec"), ns)
        missing = [f for f in FUNCS if f not in ns]
        assert not missing, f"not found in app.py: {missing}"
        self.ns, self.mode = ns, sc.get("mode", "saudi")

    # ---- scheduler
    def add_job(self, fn, trig, kwargs=None, id=None, **k):
        self.jobs[id] = Job(id, trig.run_date, fn, kwargs)

    def get_job(self, id):
        return self.jobs.get(id)

    def get_jobs(self):
        return list(self.jobs.values())

    def remove_job(self, id):
        self.jobs.pop(id, None)

    def run_until(self, end):
        while True:
            due = [j for j in self.jobs.values() if j.trigger.run_date <= end]
            if not due:
                break
            j = min(due, key=lambda j: j.trigger.run_date)
            del self.jobs[j.id]
            self.now = max(self.now, j.trigger.run_date)
            j.fn(**j.kw)
        self.now = max(self.now, end)

    # ---- the unit's world
    def _logger(self, level):
        return lambda *a: self.logs.append((self.now, level, " ".join(str(x) for x in a)))

    def length(self, rel):
        if rel == self.ns["MOON_BUILT"]:
            p = self.ns["_moon_pending_read"]() or {}
            return 50.0 if "switch_to_local" in p.get("parts", []) else 32.0
        return float(LEN.get(rel, 30))

    def build(self, parts, rel):
        if self.pieces_from is False or (self.pieces_from and self.now < self.pieces_from):
            return False
        with open(os.path.join(self.root, rel), "wb") as f:
            f.write(b"x" * 9000)
        return True

    def sound(self, kind, n=None):
        def f():
            self.sounds.append((self.now, self.now + timedelta(seconds=n or LEN[kind]), kind))
        return f

    def adhan(self, prayer):
        def f():
            n = LEN["fajr_adhan" if prayer == "Fajr" else "adhan"]
            self.sounds.append((self.now, self.now + timedelta(seconds=n), "adhan"))
            self.ns["_moon_last_adhan_at"] = self.now
            self.add_job(self.sound("dua"), Trig(self.now + timedelta(seconds=n + 1)), id=f"dua_after_{prayer}_x")
            if self.ns["should_play_takbeerat_after_adhan"](prayer):
                self.add_job(self.sound("takbeeraat"), Trig(self.now + timedelta(seconds=n + 0.5 + LEN["dua"])),
                             id=f"takbeeraat_after_{prayer}_x")
        return f

    def play(self, rel, audio_type=None, prayer_name=None):
        if self.fail_plays > 0:
            self.fail_plays -= 1
            return 0
        n = self.length(rel)
        p = self.ns["_moon_pending_read"]()
        self.moon.append((self.now, self.now + timedelta(seconds=n), prayer_name, self.ns["_moon_text"](p["parts"])))
        return 2

    def day(self, d, times, friday=False, isha=True):
        at = lambda hm: datetime.combine(d, datetime.strptime(hm, "%H:%M").time())
        for p, hm in times.items():
            if p == "Isha" and not isha:
                continue
            self.add_job(self.adhan(p), Trig(at(hm)), id=f"adhan_{p}")
        mg = at(times["Maghrib"])
        self.add_job(self.sound("asr_warning"), Trig(mg - timedelta(minutes=12 if friday else 10)), id="asr_warning")
        self.add_job(self.sound("evening"), Trig(mg + timedelta(minutes=30)), id="evening")
        if friday:
            self.add_job(self.sound("friday_prayer"), Trig(mg - timedelta(seconds=LEN["friday_prayer"] + 5)), id="friday_prayer")
        if isha:
            self.add_job(self.sound("maghrib_warning"), Trig(at(times["Isha"]) - timedelta(minutes=10)), id="maghrib_warning")


def entry(month, start, basis="trusted account", seen=True):
    return {"month": month, "year": 1448, "start": start, "seen": seen, "watch_evening": "", "basis": basis}


def run(sc):
    w = World(sc)
    w.now = sc["clock"]
    for d, times, kw in sc["days"]:
        w.day(d, times, **kw)
    for i, (t, ev) in enumerate(sorted(sc["events"], key=lambda e: e[0])):
        w.run_until(t)
        kind = ev[0]
        if kind in ("saudi", "local"):
            _, key, e = ev
            (w.ns["_moon_months"] if kind == "saudi" else w.ns["_moon_local"])[key] = e
            w.ns["_moon_announce_check"](key, w.now.date())
        elif kind == "restart":            # the process restarts: its own jobs are gone, schedule_today rebuilds
            for j in [j for j in w.jobs if j.startswith("moon_")]:
                del w.jobs[j]
            w.ns["_moon_schedule_plan"]()
        elif kind == "mode":
            w.mode = ev[1]
            for key in sorted(set(w.ns["_moon_months"]) | set(w.ns["_moon_local"])):
                w.ns["_moon_announce_check"](key, w.now.date())
        elif kind == "poll":               # the 10-minute moon.json check, with nothing new in it
            for key in sorted(set(w.ns["_moon_months"]) | set(w.ns["_moon_local"])):
                w.ns["_moon_announce_check"](key, w.now.date())
        elif kind == "test_adhan":
            w.adhan("TEST")()
        elif kind == "day":                # schedule_today at 00:01: the day's jobs, then the moon plays
            w.day(*ev[1:])
            w.ns["_moon_schedule_plan"]()
    w.run_until(sc["until"])
    return w


def check(sc, w):
    problems = []
    got = [(a.strftime("%a %H:%M:%S"), why or "") for a, _, why, _ in w.moon]
    hm = [a.strftime("%H:%M") for a, _, _, _ in w.moon]
    if "expect" in sc and hm != sc["expect"]:
        problems.append(f"plays at {hm}, expected {sc['expect']}")
    if "text" in sc and (not w.moon or w.moon[-1][3] != sc["text"]):
        problems.append(f"says: {w.moon[-1][3] if w.moon else 'nothing'}")
    for a, b, _, _ in w.moon:
        for s0, e, kind in w.sounds:
            if kind in CHAIN and a < e and s0 < b:
                problems.append(f"OVERLAPS {kind} {s0:%H:%M:%S}-{e:%H:%M:%S} at {a:%H:%M:%S}")
    warn = [l for l in w.logs if l[1] in ("warning", "error", "critical")]
    if len(warn) > sc.get("max_warnings", 2):
        problems.append(f"{len(warn)} warning/error log lines")
    if "telegram" in sc and len(w.telegram) != sc["telegram"]:
        problems.append(f"{len(w.telegram)} Telegram alerts, expected {sc['telegram']}")
    overlaps_other = [f"{kind} {s0:%H:%M}" for a, b, _, _ in w.moon for s0, e, kind in w.sounds
                      if kind not in CHAIN and a < e and s0 < b]
    return problems, got, overlaps_other


def scenarios():
    S = []
    sat, sun, mon, tue = date(2027, 2, 6), date(2027, 2, 7), date(2027, 2, 8), date(2027, 2, 9)
    T = lambda d, hm, s=0: datetime.combine(d, datetime.strptime(hm, "%H:%M").time()) + timedelta(seconds=s)
    WINTER = {"Maghrib": "16:58", "Isha": "18:35"}
    win = lambda d, **kw: (d, WINTER, kw)
    R = "1448-09"
    saudi_mon = ("saudi", R, entry(9, mon))
    base = dict(clock=T(sat, "12:00"), until=T(sun, "12:00"), days=[win(sat)])
    rpt = lambda t: f"{t} I repeat, {t[0].lower() + t[1:] if t.startswith("It ") else t}"
    SAUDI_MON = "Saudi Arabia has announced that Ramadan begins the day after tomorrow, on Monday 8 February."
    SAUDI_TEXT = rpt(SAUDI_MON)
    NOTSEEN_TEXT = rpt("The new moon was not sighted in Saudi Arabia, therefore Ramadan will begin the day after tomorrow, "
                       "on Monday 8 February.").replace("I repeat, The", "I repeat, the")

    S.append(dict(base, name="01 Saudi result at the usual time (15:20)", events=[(T(sat, "15:20"), saudi_mon)],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:20"], text=SAUDI_TEXT))
    S.append(dict(base, name="02 Arrives 4 min before Maghrib: plays at once, before the adhan",
                  events=[(T(sat, "16:54"), saudi_mon)], expect=["16:54", "18:33", "19:54", "20:54", "21:54"]))
    S.append(dict(base, name="03 Arrives 30 s before Maghrib (no time to finish): after the adhan and its dua",
                  events=[(T(sat, "16:56", 30), saudi_mon)], expect=["17:02", "18:02", "18:33", "19:02", "20:02", "21:02"]))
    S.append(dict(base, name="04 Arrives while the Maghrib adhan is playing: waits for adhan + dua",
                  events=[(T(sat, "17:00"), saudi_mon)], expect=["17:02", "18:02", "18:33", "19:02", "20:02", "21:02"]))
    S.append(dict(base, name="05 Arrives during evening dhikr: plays at once (interrupts the dhikr)",
                  events=[(T(sat, "17:40"), saudi_mon)], expect=["17:40", "18:33", "19:40", "20:40", "21:40"]))
    S.append(dict(base, name="06 Arrives 21:30: once, then before nothing (cut-off 22:00)",
                  events=[(T(sat, "21:30"), saudi_mon)], expect=["21:30"]))
    S.append(dict(base, name="07 Arrives 22:00 exactly: once", events=[(T(sat, "22:00"), saudi_mon)], expect=["22:00"]))
    S.append(dict(base, name="08 Arrives 23:15 (late): once, at once", events=[(T(sat, "23:15"), saudi_mon)], expect=["23:15"]))
    S.append(dict(base, name="09 Arrives 03:10 overnight for a start two days later: at once, hourly from 08:00",
                  clock=T(sun, "00:00"), until=T(mon, "00:00"), days=[win(sun)],
                  events=[(T(sun, "03:10"), ("saudi", R, entry(9, tue)))],
                  expect=["03:10", "08:10", "09:10", "10:10", "11:10", "12:10", "13:10", "14:10", "15:10",
                          "16:10", "16:56", "18:10", "18:33", "19:10", "20:10", "21:10"]))
    S.append(dict(base, name="10 Arrives 00:30 on the first day itself: once only",
                  clock=T(mon, "00:00"), until=T(mon, "23:59"), days=[win(mon)],
                  events=[(T(mon, "00:30"), saudi_mon)], expect=["00:30"],
                  text=rpt("Saudi Arabia has announced that Ramadan begins today, on Monday 8 February.")))
    uk_tue = ("local", R, entry(9, tue, "UK naked-eye (New Crescent Society)"))
    S.append(dict(base, name="11 UK unit (Saudi setting): UK local result differs at 21:10 → full message again, once",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "21:10"), uk_tue)],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:10"],
                  text=SAUDI_TEXT + " Local moon sighting in the UK has found that Ramadan begins on Tuesday 9 February. "
                                    "You can change this in the control panel."))
    S.append(dict(base, name="12 UK local result agrees at 20:45 → full message again (agrees), then 21:45",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "20:45"), ("local", R, entry(9, mon)))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "20:45", "21:45"],
                  text=SAUDI_TEXT + " Local moon sighting in the UK agrees: Ramadan begins on Monday 8 February."))
    S.append(dict(base, name="13 Unit outside the UK: the UK result changes nothing",
                  uk=False, events=[(T(sat, "15:20"), saudi_mon), (T(sat, "21:10"), uk_tue)],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:20"], text=SAUDI_TEXT))
    S.append(dict(base, name="14 UK unit on local moon sighting: silent at the Saudi result; plays the local one",
                  mode="local", events=[(T(sat, "15:20"), saudi_mon), (T(sat, "21:10"), uk_tue)],
                  expect=["21:10"], text=rpt("It has been announced that Ramadan begins on Tuesday 9 February.")))
    S.append(dict(base, name="15 Switches to local moon sighting at 21:15 after hearing 'differs' → says it in local wording",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "21:10"), uk_tue), (T(sat, "21:15"), ("mode", "local"))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:10", "21:15"],
                  text=rpt("It has been announced that Ramadan begins on Tuesday 9 February.")))
    S.append(dict(base, name="16 Correction at 19:05 (owner taps Not seen) → new message, repeats restart",
                  events=[(T(sat, "15:20"), ("saudi", R, entry(9, sun))),
                          (T(sat, "19:05"), ("saudi", R, entry(9, mon, "corrected by the owner on Telegram", seen=False)))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:05", "20:05", "21:05"], text=NOTSEEN_TEXT))
    S.append(dict(base, name="17 'No announcement found' default → silent", events=[
        (T(sat, "20:40"), ("saudi", R, entry(9, mon, "default: no announcement found, 30 days completed")))], expect=[]))
    S.append(dict(base, name="18 Owner taps 'That's right' (same result again) → no replay",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "15:50"), ("saudi", R, entry(9, mon, "trusted account ")))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:20"]))
    S.append(dict(base, name="19 Restart at 19:00 → the evening's repeats survive",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "19:00"), ("restart",))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:20"]))
    SUN_ALL = ["08:00", "09:00", "10:00", "11:00", "12:00", "13:00", "14:00", "15:00", "16:00", "16:56",
               "18:00", "18:33", "19:00", "20:00", "21:00"]
    S.append(dict(base, name="20 Arrives 23:59:50, restart before it played → plays 00:00, then all Sunday",
                  until=T(mon, "00:00"),
                  events=[(T(sat, "23:59", 50), saudi_mon), (T(sat, "23:59", 52), ("restart",)),
                          (T(sun, "00:01"), ("day", sun, WINTER))], expect=["00:00"] + SUN_ALL))
    S.append(dict(base, name="20b Saturday 15:20 news for Monday → Saturday's plays, then all day Sunday (day before)",
                  until=T(mon, "12:00"),
                  events=[(T(sat, "15:20"), saudi_mon), (T(sun, "00:01"), ("day", sun, WINTER)),
                          (T(mon, "00:01"), ("day", mon, WINTER))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:20"] + SUN_ALL,
                  text=rpt("Saudi Arabia has announced that Ramadan begins tomorrow, on Monday 8 February.")))
    S.append(dict(base, name="20e Saudi says NOT sighted at 20:30 → 'not sighted, therefore … the day after tomorrow'",
                  events=[(T(sat, "20:30"), ("saudi", R, entry(9, mon, seen=False)))],
                  expect=["20:30", "21:30"], text=NOTSEEN_TEXT))
    S.append(dict(base, name="20f Local-sighting household, Saudi NOT sighted, no local result → silent",
                  events=[(T(sat, "12:01"), ("mode", "local")), (T(sat, "20:30"), ("saudi", R, entry(9, mon, seen=False)))],
                  expect=[]))
    S.append(dict(base, name="20g UK, Saudi Mon, local Tue: nothing new after midnight going into Tuesday",
                  until=T(tue, "12:00"),
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "21:10"), ("local", R, entry(9, tue, "UK naked-eye (New Crescent Society)"))),
                          (T(sun, "00:01"), ("day", sun, WINTER)), (T(mon, "00:01"), ("day", mon, WINTER)),
                          (T(mon, "00:05"), ("poll",)), (T(tue, "00:01"), ("day", tue, WINTER)), (T(tue, "00:05"), ("poll",)),
                          (T(tue, "09:00"), ("poll",))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "19:20", "20:20", "21:10"] + SUN_ALL))
    S.append(dict(base, name="20c Silent nights on, news at 23:15 → plays when quiet hours end (07:00), then Sunday",
                  silent_nights=True, until=T(mon, "00:00"),
                  events=[(T(sat, "23:15"), saudi_mon), (T(sun, "00:01"), ("day", sun, WINTER))],
                  expect=["07:00"] + SUN_ALL))
    S.append(dict(base, name="20d UK unit switches to local before any local result → Saudi message stops",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "17:30"), ("mode", "local"))],
                  expect=["15:20", "16:20", "16:56", "17:20"]))
    S.append(dict(base, name="21 No speaker answers twice → retried 30 s apart, then plays",
                  no_speakers=2, events=[(T(sat, "15:20"), saudi_mon)],
                  expect=["15:21", "16:21", "16:56", "17:21", "18:33", "19:21", "20:21", "21:21"]))
    S.append(dict(base, name="22 Recordings still downloading for 7 min → plays when ready, one warning",
                  pieces_from=T(sat, "15:27"), events=[(T(sat, "15:20"), saudi_mon)],
                  expect=["15:28", "16:28", "16:56", "18:33", "19:28", "20:28", "21:28"], max_warnings=1))
    S.append(dict(base, name="23 Recordings never available → one warning, one alert at 30 min, no log flood",
                  pieces_from=False, events=[(T(sat, "15:20"), saudi_mon)], expect=[], max_warnings=2, telegram=1))
    S.append(dict(base, name="24 Test adhan pressed at 19:19:50 → the 19:20 play is skipped, not talked over",
                  events=[(T(sat, "15:20"), saudi_mon), (T(sat, "19:19", 50), ("test_adhan",))],
                  expect=["15:20", "16:20", "16:56", "17:20", "18:33", "20:20", "21:20"]))
    # Eid al-Fitr eve: takbeeraat follow the Maghrib and Isha adhans.
    mar8 = date(2027, 3, 8)
    EID = {"Maghrib": "18:00", "Isha": "19:35"}
    S.append(dict(name="25 Eid eve: arrives while Maghrib adhan + takbeeraat play → waits for the takbeeraat to end",
                  clock=T(mar8, "12:00"), until=T(mar8, "23:59"), days=[(mar8, EID, {})], eid_takbeeraat=True,
                  events=[(T(mar8, "18:02"), ("saudi", "1448-10", entry(10, date(2027, 3, 9))))],
                  expect=["18:07", "19:07", "19:33", "20:07", "21:07"],
                  text=rpt("Saudi Arabia has announced that Eid al-Fitr is tomorrow, on Tuesday 9 March.")))
    S.append(dict(name="26 Eid eve: arrives 15:10 → hourly and before both adhans, never over takbeeraat",
                  clock=T(mar8, "12:00"), until=T(mar8, "23:59"), days=[(mar8, EID, {})], eid_takbeeraat=True,
                  events=[(T(mar8, "15:10"), ("saudi", "1448-10", entry(10, date(2027, 3, 9))))],
                  expect=["15:10", "16:10", "17:10", "17:58", "19:10", "19:33", "20:10", "21:10"]))
    # Dhul Hijjah in May: Isha after 22:00, Friday content before Maghrib.
    thu, fri = date(2027, 5, 6), date(2027, 5, 7)
    MAY = {"Maghrib": "20:35", "Isha": "22:45"}
    dh = lambda d: ("saudi", "1448-12", entry(12, d))
    S.append(dict(name="27 Isha after 22:00 → repeats run on to just before the Isha adhan",
                  clock=T(thu, "12:00"), until=T(thu, "23:59"), days=[(thu, MAY, {})],
                  events=[(T(thu, "17:40"), dh(fri))], expect=["17:40", "18:40", "19:40", "20:33", "21:40", "22:43"],
                  text=rpt("Saudi Arabia has announced that the month of Dhul Hijjah begins tomorrow, on Friday 7 May. "
                           "The Day of Arafah is on Saturday 15 May, and Eid al-Adha is on Sunday 16 May.")))
    S.append(dict(name="28 Friday: 30 min of Friday content ends at Maghrib → the pre-Maghrib play goes before it",
                  clock=T(fri, "12:00"), until=T(fri, "23:59"), days=[(fri, MAY, {"friday": True})],
                  events=[(T(fri, "15:20"), dh(date(2027, 5, 8)))],
                  expect=["15:20", "16:20", "17:20", "18:20", "19:20", "20:03", "22:20", "22:43"]))
    S.append(dict(name="29 Isha joined to Maghrib (summer, no Isha adhan) → cut-off 22:00",
                  clock=T(thu, "12:00"), until=T(thu, "23:59"), days=[(thu, {"Maghrib": "21:20", "Isha": "23:30"}, {"isha": False})],
                  events=[(T(thu, "17:40"), dh(fri))], expect=["17:40", "18:40", "19:40", "20:40", "21:18", "21:40"]))
    return S


def main():
    fails = 0
    for sc in scenarios():
        try:
            w = run(sc)
            problems, got, other = check(sc, w)
        except Exception as e:
            problems, got, other = [f"CRASH {type(e).__name__}: {e}"], [], []
        fails += bool(problems)
        print(("PASS  " if not problems else "FAIL  ") + sc["name"])
        print("      plays: " + (", ".join(f"{t[4:9]}{' (' + why + ')' if why else ''}" for t, why in got) or "none"))
        if other:
            print("      note: also overlaps " + ", ".join(sorted(set(other))))
        for p in problems:
            print("      ✗ " + p)
    print("ALL PASS" if not fails else f"{fails} FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
