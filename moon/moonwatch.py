#!/usr/bin/env python3
"""Moon watch — learns Saudi Arabia's crescent announcement for Ramadan,
Shawwal (Eid al-Fitr) and Dhul Hijjah, and records it in moon/moon.json.

Runs on GitHub Actions (see .github/workflows/moonwatch.yml). Every CastAdhan
unit reads moon/moon.json from the repo and treats it as the start date of
those three months, ahead of any calculated calendar.

Sources (all optional except that at least one must answer):
  * X posts by @HaramainInfo and @insharifain — needs the X_BEARER_TOKEN
    secret (X API, pay-per-use). One final announcement post decides.
  * The same two accounts' public Telegram pages — free, slower.
  * Saudi / Gulf news feeds (Arab News, Saudi Gazette, Asharq Al-Awsat, and
    Google News filtered to those and other Gulf outlets) — free. Two
    different outlets must agree.

Local moon sighting (UK units that choose it; owner decision 11 Dec 2026): the
month begins on the EARLIER of Morocco's official date (Google News, two outlets
must agree) and the UK naked-eye date (New Crescent Society calendar feed).
Watched 15:00–23:50 UTC on the Saudi evening and the next one; written to
moon.json under "local". The owner gets each result on Telegram with buttons
to correct the day (or is asked if nothing is found).

Plan B — Telegram: every result (and "nothing found") is sent to the owner
with buttons. Tapping "Seen" / "Not seen" (or replying with those words)
rewrites moon.json, and every unit follows within about 10 minutes. Needs the
TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID secrets; without them it is skipped.

Standard library only. Exit code is non-zero when a watch evening ends with
no decision at all, so GitHub emails the repo owner.
"""
from __future__ import annotations

import html
import json
import os
import re
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

HERE = os.path.dirname(os.path.abspath(__file__))
MOON_FILE = os.path.join(HERE, "moon.json")
UA = "Mozilla/5.0 (compatible; CastAdhan-moonwatch/1.0; +https://github.com/sabreenaapa-coder/castadhan-portable)"

MAKKAH = timezone(timedelta(hours=3))
# Watch month (the 29th of which is the sighting evening) -> month it decides.
WATCH = {8: 9, 9: 10, 11: 12}
MONTH_NAME = {9: "Ramadan", 10: "Shawwal", 12: "Dhul Hijjah"}

TRUSTED_X = {"HaramainInfo": "233036802", "insharifain": "3200376049"}
TRUSTED_TG = ["HaramainInfo", "insharifain"]
RSS_FEEDS = {
    "Arab News": "https://www.arabnews.com/rss.xml",
    "Saudi Gazette": "https://www.saudigazette.com.sa/rssFeed/74",
    "Asharq Al-Awsat": "https://english.aawsat.com/feed",
}
GNEWS_OUTLETS = {"Arab News", "Saudi Gazette", "Asharq Al-Awsat", "Gulf News",
                 "Khaleej Times", "Al Arabiya English", "Al Arabiya", "Saudi Press Agency",
                 "SPA", "The National", "Gulf Business", "Zawya", "Times Kuwait"}

# Announcements have come 14:54–16:27 UTC (2023–2026). Poll every minute from
# when the job starts; write the "not seen" default at DEFAULT_AT_UTC.
POLL_SECONDS = 60
WATCH_FROM_UTC = 12           # 15:00 Makkah — watching only happens between this and STOP
DEFAULT_AT_UTC = (20, 30)     # 23:30 Makkah
STOP_AT_UTC = (21, 0)         # 00:00 Makkah

# ---------------------------------------------------------------- decision rule

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], 1)}
MON_ABBR = {k[:3]: v for k, v in MONTHS.items()}
WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]

# Posts that are progress updates, forecasts or reports from other countries.
_REJECT = re.compile(
    r"\b(yet|observator\w*|tumair|sudair|hotat|unable|difficult\w*|cloud\w*|scenario\w*|if|"
    r"expected|likely|predict\w*|astronom\w*|calls? (?:up)?on|look out|preparations?|"
    r"meeting|awaiting|due to follow|to follow|watch this space|could|may be|whether|"
    r"india|pakistan|bangladesh|uae|emirates|oman|qatar|kuwait|bahrain|indonesia|malaysia|"
    r"brunei|philippines|bangsamoro|nigeria|uk|britain|morocco|egypt|turkey|t[üu]rkiye|"
    r"iran|iraq|jordan|australia|america|usa|canada)\b|\?", re.I)
_SAUDI = re.compile(r"\b(saudi|kingdom|ksa|supreme court)\b", re.I)
_NOT_SEEN = re.compile(r"\b(not|n['’]t|no)\s+(?:been\s+)?(?:sighted|seen|sighting)\b", re.I)
_SEEN = re.compile(r"\b(?:has been|have been|was|were|is|been)\s+(?:sighted|seen)\b|"
                   r"\b(?:moon|crescent)\s+(?:sighted|seen)\b|\bsighted in saudi", re.I)
_FINAL = re.compile(r"\b(therefore|subsequently|will (?:begin|commence|be celebrated|start)|"
                    r"begins?|commence[sd]?|has commenced|key dates|celebrated|to be observed|"
                    r"tonight|tomorrow|announce[sd]?|declare[sd]?|confirm\w*|1st|eid|arafah|arafat)\b", re.I)


def _month(word: str):
    if word in MONTHS:
        return MONTHS[word]
    if len(word) <= 4 and word[:3] in MON_ABBR:      # Jan, Sept, Mar.
        return MON_ABBR[word[:3]]
    return None


def _dates_in(text: str, year_hint: int) -> list[date]:
    t = text.lower()
    found = re.findall(r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([a-z]{3,9})\.?,?\s*(\d{4})?", t)          # 21st April 2023
    found += [(d, m, y) for m, d, y in
              re.findall(r"\b([a-z]{3,9})\.?\s+(\d{1,2})(?:st|nd|rd|th)?,?\s*(\d{4})?\b", t)]   # May 27, 2026
    out = []
    for d, m, y in found:
        mm = _month(m)
        if mm:
            try:
                out.append(date(int(y or year_hint), mm, int(d)))
            except ValueError:
                pass
    return out


def expected_dates(watch_day: date, target_month: int, seen: bool) -> set[date]:
    start = watch_day + timedelta(days=1 if seen else 2)
    s = {start}
    if target_month == 12:
        s |= {start + timedelta(days=8), start + timedelta(days=9)}   # Arafah, Eid al-Adha
    return s


# Saudi-based outlets: their headlines often leave out "Saudi" (it is implied).
SAUDI_OUTLETS = {"Arab News", "Saudi Gazette", "Asharq Al-Awsat", "Saudi Press Agency", "SPA"}


def classify(text: str, watch_day: date, target_month: int, saudi_outlet: bool = False) -> str | None:
    """Return 'seen', 'not_seen' or None for one post or headline."""
    if not text or _REJECT.search(text) or not (saudi_outlet or _SAUDI.search(text)):
        return None
    return _verdict(text, watch_day, target_month)


def _verdict(text: str, watch_day: date, target_month: int) -> str | None:
    phrase = None
    if _NOT_SEEN.search(text):
        phrase = "not_seen"
    elif _SEEN.search(text):
        phrase = "seen"

    by_date = None
    ds = set(_dates_in(text, watch_day.year))
    if ds:
        S, N = expected_dates(watch_day, target_month, True), expected_dates(watch_day, target_month, False)
        if ds <= S and not ds <= N:          # every date named fits "seen"
            by_date = "seen"
        elif ds <= N and not ds <= S:
            by_date = "not_seen"
        elif not ds & (S | N):
            return None            # talks about some other date — not this decision
    else:
        # "the night of Wednesday" is the eve, not the day itself — ignore it.
        plain = re.sub(r"\b(?:night|evening|eve)\s+of\s+\w+day\b", " ", text, flags=re.I)
        wd = {w for w in WEEKDAYS if re.search(rf"\b{w}\b", plain, re.I)}
        if wd:
            seen_wd = {WEEKDAYS[d.weekday()] for d in expected_dates(watch_day, target_month, True)}
            not_wd = {WEEKDAYS[d.weekday()] for d in expected_dates(watch_day, target_month, False)}
            if wd <= seen_wd and not wd & not_wd:
                by_date = "seen"
            elif wd <= not_wd and not wd & seen_wd:
                by_date = "not_seen"
            elif not wd & (seen_wd | not_wd):
                return None        # names a day that fits neither outcome — another evening's news

    if phrase and by_date and phrase != by_date:
        return None
    verdict = phrase or by_date
    if verdict and not _FINAL.search(text) and not by_date:
        return None
    return verdict


def decide(items: list[dict], watch_day: date, target_month: int) -> dict | None:
    """items: {source, outlet, trusted, text, url}. Returns a decision or None."""
    trusted, news = {}, {}
    for it in items:
        v = classify(it["text"], watch_day, target_month,
                     it.get("trusted") or it.get("outlet") in SAUDI_OUTLETS)
        if not v:
            continue
        bucket = trusted if it.get("trusted") else news
        bucket.setdefault(v, []).append(it)
    if len(trusted) == 1:
        v, hits = next(iter(trusted.items()))
        if news.keys() - {v}:
            return None
        return _decision(v, hits, watch_day, target_month, "trusted account")
    if trusted:
        return None
    if len(news) == 1:
        v, hits = next(iter(news.items()))
        if len({h["outlet"] for h in hits}) >= 2:
            return _decision(v, hits, watch_day, target_month, "two news outlets")
    return None


def _decision(v, hits, watch_day, target_month, basis):
    seen = v == "seen"
    return {
        "start": (watch_day + timedelta(days=1 if seen else 2)).isoformat(),
        "seen": seen,
        "watch_evening": watch_day.isoformat(),
        "basis": basis,
        "sources": [{"outlet": h["outlet"], "url": h.get("url", ""), "text": h["text"][:200]} for h in hits[:4]],
    }

# ---------------------------------------------------------------- fetching

def _get(url, headers=None, timeout=20):
    # curl, not urllib: some news sites refuse Python's TLS client outright.
    # Headers go in on stdin so a token never shows in the process list.
    cfg = "".join(f'header = "{k}: {v}"\n' for k, v in (headers or {}).items())
    r = subprocess.run(["curl", "-sSL", "--fail-with-body", "--compressed", "-m", str(timeout), "-A", UA, "-K", "-", url],
                       input=cfg, capture_output=True, text=True)
    if r.returncode != 0:
        body = " ".join(r.stdout.split())[:300]
        raise RuntimeError((r.stderr.strip()[:200] or f"curl exit {r.returncode}") + (f" — {body}" if body else ""))
    return r.stdout


def _in_window(dt: datetime, watch_day: date) -> bool:
    start = datetime(watch_day.year, watch_day.month, watch_day.day, 12, 0, tzinfo=timezone.utc)
    return start <= dt <= start + timedelta(hours=10)


_x_since = {}


def _x_token() -> str:
    # Copy buttons sometimes URL-encode the key a second time ("%3D" -> "%253D").
    tok = "".join((os.environ.get("X_BEARER_TOKEN") or "").split())
    while "%25" in tok:
        tok = tok.replace("%25", "%")
    return tok


def fetch_x(watch_day: date) -> list[dict]:
    token = _x_token()
    if not token:
        return []
    out = []
    start = f"{watch_day.isoformat()}T12:00:00Z"
    for name, uid in TRUSTED_X.items():
        q = {"max_results": "20", "tweet.fields": "created_at", "exclude": "retweets,replies"}
        if name in _x_since:
            q["since_id"] = _x_since[name]
        else:
            q["start_time"] = start
        try:
            data = json.loads(_get(f"https://api.x.com/2/users/{uid}/tweets?" + urllib.parse.urlencode(q),
                                   {"Authorization": f"Bearer {token}"}))
        except Exception as e:
            print(f"x/{name}: {e}", file=sys.stderr)
            continue
        if data.get("meta", {}).get("newest_id"):
            _x_since[name] = data["meta"]["newest_id"]
        for t in data.get("data", []):
            out.append({"source": "x", "outlet": f"@{name}", "trusted": True, "text": t["text"],
                        "url": f"https://x.com/{name}/status/{t['id']}"})
    return out


def fetch_telegram(watch_day: date) -> list[dict]:
    out = []
    for ch in TRUSTED_TG:
        try:
            s = _get(f"https://t.me/s/{ch}")
        except Exception as e:
            print(f"telegram/{ch}: {e}", file=sys.stderr)
            continue
        for m in re.finditer(r'<div class="tgme_widget_message_text[^"]*"[^>]*>(.*?)</div>.*?<time datetime="([^"]+)"', s, re.S):
            try:
                dt = datetime.fromisoformat(m.group(2))
            except ValueError:
                continue
            if not _in_window(dt, watch_day):
                continue
            txt = html.unescape(" ".join(re.sub(r"<[^>]+>", " ", m.group(1)).split()))
            out.append({"source": "telegram", "outlet": f"@{ch}", "trusted": True, "text": txt,
                        "url": f"https://t.me/s/{ch}"})
    return out


def _rss_items(xml: str):
    for it in re.findall(r"<item>(.*?)</item>", xml, re.S):
        t = re.search(r"<title>(.*?)</title>", it, re.S)
        d = re.search(r"<pubDate>(.*?)</pubDate>", it)
        l = re.search(r"<link>(.*?)</link>", it, re.S)
        s = re.search(r"<source[^>]*>(.*?)</source>", it, re.S)
        if not t or not d:
            continue
        clean = lambda x: html.unescape(x.replace("<![CDATA[", "").replace("]]>", "")).strip()
        try:
            dt = parsedate_to_datetime(d.group(1).strip())
        except Exception:
            continue
        yield clean(t.group(1)), dt, clean(l.group(1)) if l else "", clean(s.group(1)) if s else ""


def fetch_news(watch_day: date) -> list[dict]:
    out = []
    for outlet, url in RSS_FEEDS.items():
        try:
            xml = _get(url)
        except Exception as e:
            print(f"rss/{outlet}: {e}", file=sys.stderr)
            continue
        for title, dt, link, _ in _rss_items(xml):
            if _in_window(dt, watch_day):
                out.append({"source": "rss", "outlet": outlet, "trusted": False, "text": title, "url": link})
    # Google News dates are coarse; keep items dated the watch day (or next) from known outlets.
    q = urllib.parse.quote(f"Saudi crescent moon sighted after:{watch_day.isoformat()}")
    try:
        xml = _get(f"https://news.google.com/rss/search?q={q}&hl=en-GB&gl=GB&ceid=GB:en")
        for title, dt, link, src in _rss_items(xml):
            outlet = src or title.rsplit(" - ", 1)[-1]
            if outlet not in GNEWS_OUTLETS or dt.date() not in (watch_day, watch_day + timedelta(days=1)):
                continue
            title = title.rsplit(" - ", 1)[0]
            out.append({"source": "gnews", "outlet": outlet, "trusted": False, "text": title, "url": link})
    except Exception as e:
        print(f"gnews: {e}", file=sys.stderr)
    return out

# ---------------------------------------------------------------- calendar + state

def hijri_for(d: date) -> tuple[int, int, int]:
    for attempt in range(4):
        try:
            data = json.loads(_get(f"https://api.aladhan.com/v1/gToH/{d.strftime('%d-%m-%Y')}"))
            h = data["data"]["hijri"]
            return int(h["day"]), int(h["month"]["number"]), int(h["year"])
        except Exception as e:
            if attempt == 3:
                raise
            print(f"aladhan: {e} — retrying", file=sys.stderr)
            time.sleep(30)


def load_state() -> dict:
    try:
        with open(MOON_FILE) as f:
            return json.load(f)
    except FileNotFoundError:
        return {"schema": 1, "months": {}}


def save_and_push(state: dict, message: str) -> None:
    state["updated_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(MOON_FILE, "w") as f:
        json.dump(state, f, indent=2, ensure_ascii=False)
        f.write("\n")
    if os.environ.get("MOONWATCH_NO_PUSH"):
        print(f"(not pushing) {message}")
        return
    git = lambda *a: subprocess.run(["git", *a], cwd=HERE, check=True)
    git("config", "user.name", "moonwatch")
    git("config", "user.email", "moonwatch@users.noreply.github.com")
    git("add", MOON_FILE)
    git("commit", "-m", message)
    for _ in range(3):
        if subprocess.run(["git", "push"], cwd=HERE).returncode == 0:
            return
        git("pull", "--rebase")
    raise RuntimeError("git push failed")


# ---------------- Plan B: Telegram to the owner, who can correct it ----------------
RUN_STARTED = time.monotonic()
RUN_BUDGET_S = 330 * 60            # the job's timeout is 350 minutes
LISTEN_UNTIL_UTC_HOUR = 12         # listen until 12:00 UTC the day after the watch evening


def _tg(method: str, payload: dict, timeout: int = 70):
    tok, chat = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip(), os.environ.get("TELEGRAM_CHAT_ID", "").strip()
    if not tok or not chat or os.environ.get("MOONWATCH_NO_TELEGRAM"):
        return None
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/{method}",
                                 data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.load(r)
    except Exception as e:                                  # never print the URL (it holds the token)
        print(f"Telegram {method} failed: {type(e).__name__}: {getattr(e, 'code', '')}", file=sys.stderr)
        return None


def _chat_id() -> str:
    return os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def _fmt(d: date) -> str:
    return f"{d:%A} {d.day} {d:%B %Y}"


def telegram_ask(state: dict, key: str, target: int, year: int, watch_day: date, entry: dict | None,
                 evidence: list | None = None) -> bool:
    """Send the result (or 'nothing found') with correction buttons; remember to listen."""
    seen_start, not_seen_start = watch_day + timedelta(days=1), watch_day + timedelta(days=2)
    name = MONTH_NAME[target]
    if entry and not str(entry.get("basis", "")).startswith("default"):
        head = (f"🌙 {name} {year}: Saudi Arabia says the crescent was "
                f"{'SEEN' if entry['seen'] else 'NOT seen'}.\n{name} begins {_fmt(date.fromisoformat(entry['start']))}.\n"
                f"Source: {entry.get('basis', '')}\n\nAll CastAdhan units are following this now.")
    elif entry:
        head = (f"⚠️ {name} {year}: no Saudi announcement found tonight, so units assume the month "
                f"completes 30 days — {name} begins {_fmt(not_seen_start)}.")
    else:
        head = (f"⚠️ {name} {year}: the moon watch found no confirmed Saudi announcement tonight "
                f"({watch_day:%A %d %B}). Units are unchanged.")
    if evidence:
        head += "\n\nWhat it did find (not enough to decide on its own):\n" + "\n".join(
            f"• {e['outlet']}: {e['text'][:160]}" for e in evidence[:4])
    is_real = bool(entry) and not str(entry.get("basis", "")).startswith("default")
    text = head + ("\n\nIf this is wrong, tap the right answer (or reply \"seen\" or \"not seen\")." if is_real else
                   "\n\nIf you know the result, tap it (or reply \"seen\" or \"not seen\"). "
                   "Please only answer about TONIGHT's sighting in Saudi Arabia.")
    rows = [[{"text": "✅ That's right", "callback_data": f"mw|{key}|ok"}]] if is_real else []
    kb = {"inline_keyboard": rows + [
        [{"text": f"🌙 Seen — begins {seen_start:%a %d %b}", "callback_data": f"mw|{key}|seen"}],
        [{"text": f"☁️ Not seen — begins {not_seen_start:%a %d %b}", "callback_data": f"mw|{key}|notseen"}]]}
    r = _tg("sendMessage", {"chat_id": _chat_id(), "text": text, "reply_markup": kb})
    if not r or not r.get("ok"):
        return False
    until = datetime.combine(watch_day + timedelta(days=1), datetime.min.time(), timezone.utc) \
        + timedelta(hours=LISTEN_UNTIL_UTC_HOUR)
    state["telegram"] = {"key": key, "target": target, "year": year, "watch_evening": watch_day.isoformat(),
                         "sent_unix": int(r["result"]["date"]), "message_id": r["result"].get("message_id"),
                         "listen_until": until.strftime("%Y-%m-%dT%H:%M:%SZ"), "done": False}
    return True


def apply_owner_answer(state: dict, answer: str) -> str:
    """'ok' | 'seen' | 'notseen' → change moon.json (except ok) and return the reply text."""
    t = state["telegram"]
    key, target, watch_day = t["key"], t["target"], date.fromisoformat(t["watch_evening"])
    name = MONTH_NAME[target]
    if answer == "ok":
        e = state["months"].get(key)
        if not e or str(e.get("basis", "")).startswith("default"):
            return ("That one is only a guess, so it stays open for the real announcement. "
                    "If you know tonight's result, tap Seen or Not seen.")
        e["confirmed_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        save_and_push(state, f"moon: owner confirmed {name} {t['year']}")
        return "✅ Thanks — keeping it as it is. You can still tap Seen or Not seen until noon tomorrow."
    seen = answer == "seen"
    start = watch_day + timedelta(days=1 if seen else 2)
    old = state["months"].get(key)
    if old and old.get("seen") == seen and old.get("start") == start.isoformat() \
            and not str(old.get("basis", "")).startswith("default"):
        return f"That's already what the units have: {name} begins {_fmt(start)}."
    state["months"][key] = {"start": start.isoformat(), "seen": seen, "watch_evening": watch_day.isoformat(),
                            "basis": "corrected by the owner on Telegram", "sources": [],
                            "decided_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    save_and_push(state, f"moon: owner correction — {name} {t['year']} begins {start} "
                         f"({'seen' if seen else 'not seen'})")
    return (f"✏️ Corrected: crescent {'seen' if seen else 'not seen'}, {name} begins {_fmt(start)}.\n"
            f"Units pick this up within about 10 minutes and announce it.")


def _parse_answer(upd: dict, key: str, message_id=None):
    """(answer, callback_id) from one Telegram update, only from the owner's chat,
    and only a button on the latest message (an old message's buttons are ignored)."""
    cq = upd.get("callback_query")
    if cq:
        msg = cq.get("message") or {}
        chat = str((msg.get("chat") or {}).get("id", ""))
        parts = str(cq.get("data", "")).split("|")
        if message_id is not None and msg.get("message_id") != message_id:
            return None, cq.get("id")
        if chat == _chat_id() and len(parts) == 3 and parts[0] == "mw" and parts[1] == key \
                and parts[2] in ("ok", "seen", "notseen"):
            return parts[2], cq.get("id")
        return None, cq.get("id")
    m = upd.get("message") or {}
    if str((m.get("chat") or {}).get("id", "")) != _chat_id():
        return None, None
    txt = re.sub(r"[^a-z ]", "", str(m.get("text", "")).lower()).strip()
    if txt in ("not seen", "notseen", "not sighted"):
        return "notseen", None
    if txt in ("seen", "sighted"):
        return "seen", None
    if txt in ("ok", "correct", "thats right", "yes"):
        return "ok", None
    return None, None


def _open_questions(state: dict) -> list:
    now = datetime.now(timezone.utc)
    out = []
    for name in ("telegram", "telegram_local"):
        t = state.get(name) or {}
        if t and not t.get("done") and \
                now < datetime.strptime(t["listen_until"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc):
            out.append((name, t))
    return out


def telegram_poll(state: dict, timeout: int = 50) -> bool:
    """One long-poll for the owner's answers (Saudi and local questions). Returns
    False when no question is open (the caller then sleeps instead)."""
    qs = _open_questions(state)
    if not qs:
        return False
    offset = state.get("tg_offset") or (state.get("telegram") or {}).get("offset")
    payload = {"timeout": timeout, "allowed_updates": ["callback_query", "message"]}
    if offset:
        payload["offset"] = offset
    r = _tg("getUpdates", payload, timeout=timeout + 20)
    if not r or not r.get("ok"):
        time.sleep(min(30, timeout))
        return True
    for upd in r.get("result", []):
        offset = upd["update_id"] + 1
        when = (upd.get("callback_query") or {}).get("message", {}).get("date") \
            if upd.get("callback_query") else (upd.get("message") or {}).get("date", 0)
        acked = False
        for name, t in qs:
            if name == "telegram":
                answer, cb = _parse_answer(upd, t["key"], t.get("message_id"))
                if answer and not upd.get("callback_query") and int(when or 0) < t["sent_unix"]:
                    answer = None
            else:
                answer, cb = _parse_local_answer(upd, t["key"], t.get("message_id"))
            if cb and not acked:
                _tg("answerCallbackQuery", {"callback_query_id": cb})
                acked = True
            if answer:
                reply = apply_owner_answer(state, answer) if name == "telegram" else apply_local_answer(state, answer)
                _tg("sendMessage", {"chat_id": _chat_id(), "text": reply})
                print(f"Owner answered ({name}): {answer}")
                break
    if offset:
        state["tg_offset"] = offset
    return True


def telegram_listen(state: dict) -> None:
    """Wait for the owner's answers until every listen window or this run's budget ends."""
    if not _open_questions(state):
        return
    print("Listening for the owner's answers on Telegram")
    while time.monotonic() - RUN_STARTED < RUN_BUDGET_S and telegram_poll(state):
        pass
    if state.get("tg_offset"):                       # tell Telegram these are handled
        _tg("getUpdates", {"offset": state["tg_offset"], "timeout": 0}, timeout=15)


def _listen_window_open(state: dict) -> bool:
    return bool(_open_questions(state))


def telegram_test() -> int:
    r = _tg("sendMessage", {"chat_id": _chat_id(), "text": "🌙 Moon watch test: Telegram works. "
                            "On announcement evenings you'll get the result here, with buttons to correct it."})
    print("Telegram test:", "sent" if r and r.get("ok") else "FAILED (check the two secrets)")
    return 0 if r and r.get("ok") else 1


def selftest() -> int:
    """One cheap X API call (5 posts, about $0.025) to prove the key works."""
    if not os.environ.get("X_BEARER_TOKEN"):
        print("X_BEARER_TOKEN is not set", file=sys.stderr)
        return 1
    raw = os.environ["X_BEARER_TOKEN"]
    tok = _x_token()
    # Shape only — never the key itself.
    print(f"key shape: {len(raw)} chars, {len(tok)} after trimming; whitespace inside: "
          f"{any(c.isspace() for c in raw.strip())}; starts like an X app key: {tok.startswith('AAAAAAAAAAAAAAAAAAAAA')}; "
          f"contains %: {'%' in tok}; was double-encoded: {len(tok) != len(raw.strip())}")
    q = urllib.parse.urlencode({"max_results": "5", "tweet.fields": "created_at", "exclude": "retweets,replies"})
    data, err = None, None
    for candidate in dict.fromkeys([tok, urllib.parse.unquote(tok)]):
        try:
            data = json.loads(_get(f"https://api.x.com/2/users/{TRUSTED_X['HaramainInfo']}/tweets?{q}",
                                   {"Authorization": f"Bearer {candidate}"}))
            print("worked with the key " + ("as pasted" if candidate == tok else "URL-decoded"))
            break
        except Exception as e:
            err = e
    if data is None:
        print(f"X API call failed: {err}", file=sys.stderr)
        return 1
    posts = data.get("data", [])
    for t in posts:
        print(t.get("created_at"), "|", " ".join(t["text"].split())[:90])
    print(f"X key works: read {len(posts)} posts from @HaramainInfo")
    return 0 if posts else 1


# ---------------- Local moon sighting (UK units only; owner decision 11 Dec 2026) ----------------
# "Local moon sighting" follows the Ghamkol Sharif rule (back-tested 17/18, 2017–2026):
# the month begins on the EARLIER of Morocco's official date and the UK naked-eye date.
# Results go in moon.json under "local" (older units ignore that key):
#   "local": {"1448-09": {"start", "seen", "watch_evening", "basis", "uk", "morocco", ...}}
NCS_ICS = "https://newcrescentsociety.org/api/calendar/ics/subscribe"
LOCAL_FROM_UTC = 15                # local watching: 15:00–23:50 UTC on the Saudi evening and the next
LOCAL_SILENT_AFTER = (22, 30)      # no result by 22:30 UTC = nothing was seen that evening
LOCAL_STOP_UTC = (23, 50)
UK_EVERY_S, MOROCCO_EVERY_S = 300, 120
_TARGET_RX = {9: r"rama", 10: r"shaw", 12: r"hij"}            # New Crescent Society month names
_BEFORE_RX = {9: r"sha.?b", 10: r"rama", 12: r"q[ai].?d"}     # the month before
_MA_TOPIC = {9: r"ramada?h?n", 10: r"eid\s*(?:al|ul)?[- ]?fitr|shaww?al",
             12: r"dhu\S*\s*(?:al)?[- ]?hijj?ah|eid\s*(?:al|ul)?[- ]?adha|arafa"}
_MA_QUERY = {9: "Morocco Ramadan moon", 10: "Morocco Eid al-Fitr moon", 12: "Morocco Eid al-Adha Dhul Hijjah moon"}
_REJECT_MA = re.compile(_REJECT.pattern.replace("morocco|", "saudi|ksa|algeria|tunisia|libya|mauritania|")
                        .replace(r"\b(yet|", r"\b(conduct\w*|perform\w*|to sight|will sight|sighting (?:on|this|tomorrow)|yet|"), re.I)


def classify_morocco(text: str, watch_day: date, target_month: int) -> str | None:
    """'seen', 'not_seen' or None for one headline about Morocco's own decision."""
    if not text or not re.search(r"\bmorocc", text, re.I) or _REJECT_MA.search(text):
        return None
    if not re.search(_MA_TOPIC[target_month], text, re.I):
        return None
    return _verdict(text, watch_day, target_month)


def decide_morocco(items: list[dict], watch_day: date, target_month: int) -> dict | None:
    """Two different outlets must agree, with nothing saying otherwise."""
    votes = {}
    for it in items:
        v = classify_morocco(it["text"], watch_day, target_month)
        if v:
            votes.setdefault(v, []).append(it)
    if len(votes) != 1:
        return None
    v, hits = next(iter(votes.items()))
    if len({h["outlet"] for h in hits}) < 2:
        return None
    seen = v == "seen"
    return {"start": (watch_day + timedelta(days=1 if seen else 2)).isoformat(), "seen": seen,
            "watch_evening": watch_day.isoformat(), "basis": "Morocco (two news outlets)",
            "sources": [{"outlet": h["outlet"], "url": h.get("url", ""), "text": h["text"][:200]} for h in hits[:3]]}


def fetch_morocco(evening: date, target_month: int) -> list[dict]:
    q = urllib.parse.quote(f"{_MA_QUERY[target_month]} after:{evening.isoformat()}")
    out = []
    try:
        xml = _get(f"https://news.google.com/rss/search?q={q}&hl=en-GB&gl=GB&ceid=GB:en")
        for title, dt, link, src in _rss_items(xml):
            if dt.date() not in (evening, evening + timedelta(days=1)):
                continue
            outlet = src or title.rsplit(" - ", 1)[-1]
            out.append({"source": "gnews", "outlet": outlet, "text": title.rsplit(" - ", 1)[0], "url": link})
    except Exception as e:
        print(f"gnews/morocco: {e}", file=sys.stderr)
    return out


def fetch_uk_ics() -> str:
    return _get(NCS_ICS, timeout=60)


def _ics_events(ics: str):
    text = re.sub(r"\r?\n[ \t]", "", ics)                       # unfold long lines
    for block in text.split("BEGIN:VEVENT")[1:]:
        d = re.search(r"DTSTART(?:;VALUE=DATE)?:(\d{8})", block)
        s = re.search(r"SUMMARY:([^\r\n]*)", block)
        if d and s:
            yield date(int(d[1][:4]), int(d[1][4:6]), int(d[1][6:8])), s.group(1).strip()


def parse_uk(ics: str, watch_day: date, target_month: int) -> dict | None:
    """The UK naked-eye result from the New Crescent Society calendar, which only
    lists days once they are confirmed: "1 Ramadan 1448 • Month Begins" gives the
    start; "30 Sha'ban 1448" alone means not seen on the evening before it."""
    ev = list(_ics_events(ics))
    thirty = {d for d, s in ev if s.startswith("30 ") and re.search(_BEFORE_RX[target_month], s, re.I)}
    for d, s in ev:
        m = re.match(r"1 (\D+?) \d{4}\b", s)
        if m and re.search(_TARGET_RX[target_month], m[1], re.I) and \
                watch_day + timedelta(days=1) <= d <= watch_day + timedelta(days=3):
            seen = (d - timedelta(days=1)) not in thirty
            return {"start": d.isoformat(), "seen": seen,
                    "watch_evening": (d - timedelta(days=1 if seen else 2)).isoformat(),
                    "basis": "UK naked-eye (New Crescent Society)"}
    for d in sorted(thirty):
        if watch_day <= d - timedelta(days=1) <= watch_day + timedelta(days=1):
            return {"start": (d + timedelta(days=1)).isoformat(), "seen": False,
                    "watch_evening": (d - timedelta(days=1)).isoformat(),
                    "basis": "UK naked-eye (New Crescent Society)"}
    return None


def _silent_deadline(evening: date) -> datetime:
    return datetime(evening.year, evening.month, evening.day, *LOCAL_SILENT_AFTER, tzinfo=timezone.utc)


def local_decide(uk: dict | None, ma: dict | None, watch_day: date, now: datetime) -> dict | None:
    """The earlier of the two starts — decided once the missing source (if any)
    can no longer name an earlier day: every evening whose 22:30 UTC has passed
    without a result counts as "not seen" for it."""
    known = [r for r in (uk, ma) if r]
    if not known:
        return None
    best = min(known, key=lambda r: r["start"])
    if len(known) < 2:
        ev = watch_day
        while now >= _silent_deadline(ev):
            ev += timedelta(days=1)
        if (ev + timedelta(days=1)).isoformat() < best["start"]:
            return None                       # the missing one could still be earlier
    both = len(known) == 2
    who = ("UK naked-eye and Morocco agree" if both and uk["start"] == ma["start"] else
           best["basis"] + (" (the earlier of the two)" if both else " (the other gave no result)"))
    return {"start": best["start"], "seen": best["seen"], "watch_evening": best["watch_evening"],
            "basis": who, "uk": uk, "morocco": ma}


_local_cache: dict = {}     # key -> {"uk", "uk_at", "ma", "ma_at"} for this run


def local_jobs(state: dict, now: datetime) -> list[str]:
    """Months whose local result is still being watched right now."""
    if not (LOCAL_FROM_UTC <= now.hour and (now.hour, now.minute) < LOCAL_STOP_UTC):
        return []
    out = []
    for key, e in (state.get("months") or {}).items():
        try:
            evening = date.fromisoformat(e["watch_evening"])
        except (KeyError, ValueError):
            continue
        if now.date() not in (evening, evening + timedelta(days=1)):
            continue
        loc = (state.get("local") or {}).get(key) or {}
        if str(loc.get("basis", "")).startswith("corrected by the owner"):
            continue
        if loc and loc.get("decided_on", "") < now.date().isoformat():
            continue                         # decided on an earlier evening
        out.append(key)
    return out


def local_step(state: dict, key: str, now: datetime) -> None:
    e = state["months"][key]
    evening, target, year = date.fromisoformat(e["watch_evening"]), int(key[5:]), int(key[:4])
    c = _local_cache.setdefault(key, {"uk": None, "uk_at": 0.0, "ma": None, "ma_at": 0.0})
    t = time.monotonic()
    if t - c["uk_at"] >= UK_EVERY_S:
        c["uk_at"] = t
        try:
            c["uk"] = parse_uk(fetch_uk_ics(), evening, target) or c["uk"]
        except Exception as ex:
            print(f"uk/ncs: {ex}", file=sys.stderr)
    if t - c["ma_at"] >= MOROCCO_EVERY_S and not (c["ma"] and c["ma"]["watch_evening"] < now.date().isoformat()):
        c["ma_at"] = t
        for ev in (evening, evening + timedelta(days=1)):
            if ev <= now.date():
                d = decide_morocco(fetch_morocco(ev, target), ev, target)
                if d and (not c["ma"] or d["start"] < c["ma"]["start"]):
                    c["ma"] = d
    d = local_decide(c["uk"], c["ma"], evening, now)
    old = (state.setdefault("local", {})).get(key)
    if not d:
        if now >= _silent_deadline(evening + timedelta(days=1)) and \
                (state.get("telegram_local") or {}).get("key") != key:
            if telegram_ask_local(state, key, target, year, evening, None):
                save_and_push(state, "moon: no local result — asked the owner on Telegram")
        return
    if old and old.get("start") == d["start"] and bool(old.get("uk")) == bool(d["uk"]) \
            and bool(old.get("morocco")) == bool(d["morocco"]):
        return
    d["decided_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
    d["decided_on"] = now.date().isoformat()
    state["local"][key] = d
    name = MONTH_NAME[target]
    try:
        save_and_push(state, f"moon: local moon sighting — {name} {year} begins {d['start']} ({d['basis']})")
    except Exception:
        # not published: forget it so the next pass (2–5 minutes) decides and pushes again
        if old:
            state["local"][key] = old
        else:
            state["local"].pop(key, None)
        raise
    if not old or old.get("start") != d["start"]:
        if telegram_ask_local(state, key, target, year, evening, d):
            save_and_push(state, "moon: local result sent to the owner on Telegram")


def _src_line(label: str, r: dict | None) -> str:
    if not r:
        return f"{label}: no result found"
    return f"{label}: {'seen' if r['seen'] else 'not seen'} — begins {_fmt(date.fromisoformat(r['start']))}"


def telegram_ask_local(state: dict, key: str, target: int, year: int, evening: date, d: dict | None) -> bool:
    name = MONTH_NAME[target]
    if d:
        head = (f"🌙 Local moon sighting (UK units): {name} {year} begins {_fmt(date.fromisoformat(d['start']))}.\n"
                f"{_src_line('UK naked-eye', d.get('uk'))}\n{_src_line('Morocco', d.get('morocco'))}\n"
                f"(The earlier of the two is used.)\n\nUK units on the Saudi setting hear this as a comparison. "
                f"If it is wrong, tap the right day.")
    else:
        head = (f"⚠️ Local moon sighting (UK units): no UK or Morocco result found for {name} {year}. "
                f"Units on that setting are using the expected date. If you know the day, tap it.")
    days = [evening + timedelta(days=i) for i in (1, 2, 3)]
    rows = [[{"text": "✅ That's right", "callback_data": f"ml|{key}|ok"}]] if d else []
    rows += [[{"text": f"Begins {x:%a %d %b}", "callback_data": f"ml|{key}|{x.isoformat()}"}]
             for x in days if not d or x.isoformat() != d["start"]]
    r = _tg("sendMessage", {"chat_id": _chat_id(), "text": head, "reply_markup": {"inline_keyboard": rows}})
    if not r or not r.get("ok"):
        return False
    until = datetime.combine(evening + timedelta(days=2), datetime.min.time(), timezone.utc) \
        + timedelta(hours=LISTEN_UNTIL_UTC_HOUR)
    state["telegram_local"] = {"key": key, "target": target, "year": year, "watch_evening": evening.isoformat(),
                               "sent_unix": int(r["result"]["date"]), "message_id": r["result"].get("message_id"),
                               "listen_until": until.strftime("%Y-%m-%dT%H:%M:%SZ"), "done": False}
    return True


def apply_local_answer(state: dict, answer: str) -> str:
    t = state["telegram_local"]
    key, name = t["key"], MONTH_NAME[t["target"]]
    e = state.setdefault("local", {}).get(key)
    if answer == "ok":
        if not e:
            return "There is no local result to confirm yet — tap the day it begins."
        e["confirmed_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        save_and_push(state, f"moon: owner confirmed local {name} {t['year']}")
        return "✅ Thanks — keeping it as it is."
    start = date.fromisoformat(answer)
    if e and e.get("start") == answer:
        return f"That's already what the units have: {name} begins {_fmt(start)}."
    state["local"][key] = {"start": answer, "seen": None, "watch_evening": t["watch_evening"],
                           "basis": "corrected by the owner on Telegram", "uk": (e or {}).get("uk"),
                           "morocco": (e or {}).get("morocco"),
                           "decided_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           "decided_on": datetime.now(timezone.utc).date().isoformat()}
    save_and_push(state, f"moon: owner correction — local {name} {t['year']} begins {answer}")
    return f"✏️ Corrected: local moon sighting — {name} begins {_fmt(start)}. Units follow within about 10 minutes."


def _parse_local_answer(upd: dict, key: str, message_id=None):
    cq = upd.get("callback_query")
    if not cq:
        return None, None
    msg = cq.get("message") or {}
    parts = str(cq.get("data", "")).split("|")
    if len(parts) != 3 or parts[0] != "ml" or parts[1] != key:
        return None, None
    if (message_id is not None and msg.get("message_id") != message_id) or \
            str((msg.get("chat") or {}).get("id", "")) != _chat_id():
        return None, cq.get("id")
    a = parts[2]
    if a == "ok" or re.fullmatch(r"\d{4}-\d{2}-\d{2}", a):
        return a, cq.get("id")
    return None, cq.get("id")


def _saudi_watch(state: dict, now: datetime) -> dict | None:
    """Tonight's Saudi watch, or None when there is nothing to watch for."""
    if not (WATCH_FROM_UTC <= now.hour < STOP_AT_UTC[0]):
        return None
    makkah_today = now.astimezone(MAKKAH).date()
    day, month, year = hijri_for(makkah_today)
    if month not in WATCH or day not in (28, 29, 30):
        print(f"{makkah_today}: {day}/{month}/{year} AH — not a watch evening")
        return None
    target = WATCH[month]
    key = f"{year}-{target:02d}"
    have = state["months"].get(key)
    # A "not found" default written on an earlier evening is provisional: AlAdhan's
    # day count can be a day off Saudi Arabia's, so keep watching for the real one.
    provisional = bool(have) and str(have.get("basis", "")).startswith("default") \
        and have.get("watch_evening") != makkah_today.isoformat()
    if have and not provisional:
        print(f"{key} already decided: {have}")
        return None
    may_default = day in (29, 30) and not have
    print(f"Watching for {MONTH_NAME[target]} {year} (AlAdhan day {day}); default allowed: {may_default}")
    return {"day": makkah_today, "target": target, "year": year, "key": key, "have": have,
            "may_default": may_default, "seen_any": False, "evidence": {}, "status": "waiting", "rc": 0}


def _saudi_step(state: dict, w: dict) -> None:
    """One poll of the Saudi sources; sets w["status"] to "decided" or "ended"."""
    day, target, year, key = w["day"], w["target"], w["year"], w["key"]
    items = fetch_x(day) + fetch_telegram(day) + fetch_news(day)
    for i in items:
        if classify(i["text"], day, target, i.get("trusted") or i.get("outlet") in SAUDI_OUTLETS):
            w["evidence"][i["text"]] = i
    w["seen_any"] |= any(re.search(r"crescent|sighting|moon", i["text"], re.I) and
                         _SAUDI.search(i["text"]) for i in items)
    d = decide(items, day, target)
    t = datetime.now(timezone.utc)
    if d:
        d["decided_utc"] = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        state["months"][key] = d
        save_and_push(state, f"moon: {MONTH_NAME[target]} {year} begins {d['start']} "
                             f"({'seen' if d['seen'] else 'not seen'}; {d['basis']})")
        print(json.dumps(d, indent=2, ensure_ascii=False))
        if telegram_ask(state, key, target, year, day, d):
            save_and_push(state, "moon: result sent to the owner on Telegram")
        w["status"] = "decided"
        return
    if w["may_default"] and w["seen_any"] and (t.hour, t.minute) >= DEFAULT_AT_UTC:
        d = {"start": (day + timedelta(days=2)).isoformat(), "seen": False,
             "watch_evening": day.isoformat(), "basis": "default: no announcement found, 30 days completed",
             "sources": [], "decided_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")}
        state["months"][key] = d
        save_and_push(state, f"moon: {MONTH_NAME[target]} {year} begins {d['start']} (default — no announcement found)")
        print("No announcement found — wrote the 30-day default", file=sys.stderr)
        if telegram_ask(state, key, target, year, day, d, list(w["evidence"].values())):
            save_and_push(state, "moon: default sent to the owner on Telegram")
        else:
            w["rc"] = 1   # no Telegram: GitHub's failure email is the alert
        w["status"] = "decided"
        return
    if (t.hour, t.minute) >= STOP_AT_UTC:
        print("Watch ended with no decision", file=sys.stderr)
        asked_before = (state.get("telegram") or {}).get("key") == key
        # Ask when it matters: a 29th/30th with nothing at all, or any evening (even
        # AlAdhan's 28th, which can be Saudi Arabia's 29th) with partial evidence.
        # Not again on a later evening of the same month with nothing new.
        if (w["evidence"] or (w["may_default"] and not asked_before)) and \
                telegram_ask(state, key, target, year, day, w["have"], list(w["evidence"].values())):
            save_and_push(state, "moon: no result — asked the owner on Telegram")
        elif (w["may_default"] or w["evidence"]) and not asked_before:
            w["rc"] = 1
        w["status"] = "ended"


def main() -> int:
    if os.environ.get("MOONWATCH_SELFTEST") == "true":
        return selftest()
    if os.environ.get("MOONWATCH_TELEGRAM_TEST") == "true":
        return telegram_test()
    now = datetime.now(timezone.utc)
    makkah_today = now.astimezone(MAKKAH).date()
    state = load_state()

    # Keep the repo "active" so GitHub never disables this scheduled workflow (60-day rule).
    if makkah_today.day == 1 and not state.get("heartbeat_utc", "").startswith(now.strftime("%Y-%m")):
        state["heartbeat_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        save_and_push(state, "chore(moon): monthly heartbeat")

    # Saudi watching happens 12:00–21:00 UTC (15:00–24:00 Makkah); local moon sighting
    # 15:00–23:50 UTC on the Saudi evening and the next. Owner answers on Telegram are
    # read throughout, and after both are done until the listen window closes.
    try:
        saudi = _saudi_watch(state, now)
    except Exception as ex:                          # never let the Saudi side stop the local watch
        print(f"saudi watch: {type(ex).__name__}: {ex}", file=sys.stderr)
        saudi = {"status": "error", "rc": 1}
    while True:
        if saudi and saudi["status"] == "waiting":
            try:
                _saudi_step(state, saudi)
            except Exception as ex:
                print(f"saudi step: {type(ex).__name__}: {ex}", file=sys.stderr)
                saudi["status"], saudi["rc"] = "error", 1
        t = datetime.now(timezone.utc)
        local = local_jobs(state, t)
        for key in local:
            try:
                local_step(state, key, t)
            except Exception as ex:                  # never let the local watch stop the Saudi one
                print(f"local {key}: {type(ex).__name__}: {ex}", file=sys.stderr)
        if not local and not (saudi and saudi["status"] == "waiting"):
            break
        if time.monotonic() - RUN_STARTED > RUN_BUDGET_S:
            print("Run time used up — the next scheduled start carries on watching")
            return 0
        if not telegram_poll(state, timeout=POLL_SECONDS - 10):
            time.sleep(POLL_SECONDS)
    telegram_listen(state)
    return saudi["rc"] if saudi else 0


if __name__ == "__main__":
    sys.exit(main())
