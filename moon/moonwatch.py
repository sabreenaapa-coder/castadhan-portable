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
    data = json.loads(_get(f"https://api.aladhan.com/v1/gToH/{d.strftime('%d-%m-%Y')}"))
    h = data["data"]["hijri"]
    return int(h["day"]), int(h["month"]["number"]), int(h["year"])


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


def main() -> int:
    if os.environ.get("MOONWATCH_SELFTEST") == "true":
        return selftest()
    now = datetime.now(timezone.utc)
    makkah_today = now.astimezone(MAKKAH).date()
    state = load_state()

    # Keep the repo "active" so GitHub never disables this scheduled workflow (60-day rule).
    if makkah_today.day == 1 and not state.get("heartbeat_utc", "").startswith(now.strftime("%Y-%m")):
        state["heartbeat_utc"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        save_and_push(state, "chore(moon): monthly heartbeat")

    day, month, year = hijri_for(makkah_today)
    if month not in WATCH or day not in (28, 29, 30):
        print(f"{makkah_today}: {day}/{month}/{year} AH — not a watch evening")
        return 0
    target = WATCH[month]
    key = f"{year}-{target:02d}"
    if key in state["months"]:
        print(f"{key} already decided: {state['months'][key]}")
        return 0
    may_default = day in (29, 30)
    print(f"Watching for {MONTH_NAME[target]} {year} (AlAdhan day {day}); default allowed: {may_default}")

    seen_any_session = False
    while True:
        items = fetch_x(makkah_today) + fetch_telegram(makkah_today) + fetch_news(makkah_today)
        seen_any_session |= any(re.search(r"crescent|sighting|moon", i["text"], re.I) and
                                _SAUDI.search(i["text"]) for i in items)
        d = decide(items, makkah_today, target)
        if d:
            d["decided_utc"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            state["months"][key] = d
            save_and_push(state, f"moon: {MONTH_NAME[target]} {year} begins {d['start']} "
                                 f"({'seen' if d['seen'] else 'not seen'}; {d['basis']})")
            print(json.dumps(d, indent=2, ensure_ascii=False))
            return 0
        t = datetime.now(timezone.utc)
        if may_default and seen_any_session and (t.hour, t.minute) >= DEFAULT_AT_UTC:
            d = {"start": (makkah_today + timedelta(days=2)).isoformat(), "seen": False,
                 "watch_evening": makkah_today.isoformat(), "basis": "default: no announcement found, 30 days completed",
                 "sources": [], "decided_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")}
            state["months"][key] = d
            save_and_push(state, f"moon: {MONTH_NAME[target]} {year} begins {d['start']} (default — no announcement found)")
            print("No announcement found — wrote the 30-day default", file=sys.stderr)
            return 1   # still alert the owner
        if (t.hour, t.minute) >= STOP_AT_UTC:
            print("Watch ended with no decision", file=sys.stderr)
            return 1 if may_default else 0
        time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    sys.exit(main())
