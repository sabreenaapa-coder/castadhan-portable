#!/usr/bin/env python3
"""Replays real past watch evenings through the moon-watch decision rule.

Posts are @HaramainInfo's own posts from those evenings (text as shown on X,
some cut short), in the order they were posted, including the progress
updates that came before each result. Headlines are Google News results for
the 2026 evenings. Run:  python3 -I moon/test_moonwatch.py
"""
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from moonwatch import decide  # noqa: E402

H = lambda t, utc: {"outlet": "@HaramainInfo", "trusted": True, "text": t, "utc": utc}
N = lambda t, outlet: {"outlet": outlet, "trusted": False, "text": t, "utc": "news"}

EVENINGS = [
    # (name, watch evening, target month, posts in time order, expected start, seen)
    ("Ramadan 1444", date(2023, 3, 21), 9, [
        H("Preparations to sight the #Ramadan1444 crescent have started in Saudi Arabia.\n\nWatch this space for latest updates!", "14:27"),
        H("Preparations for the search of the crescent moon for the month of #Ramadan 1444 are underway at the Tumair observatory.", "14:44"),
        H("NEWS | The crescent moon has NOT been sighted in Saudi Arabia. Subsequently, #Ramadan will commence on the night of Wednesday, the first day", "15:13"),
    ], date(2023, 3, 23), False),
    ("Shawwal 1444", date(2023, 4, 20), 10, [
        H("Preparations in Tumair to sight the Shawwal crescent. \n\nOfficial updates to follow soon. In sha Allah", "14:22"),
        H("NEWS | The crescent moon has been sighted in Saudi Arabia. #EidAlFitr will be celebrated on Friday 21st April 2023.\n\nMay Allah ﷻ accept our ", "15:26"),
    ], date(2023, 4, 21), True),
    ("Dhul Hijjah 1444", date(2023, 6, 18), 12, [
        H("Crescent observation committees in the Kingdom of Saudi Arabia are finalising preparations to investigate the sighting of the crescent moon ", "15:07"),
        H("NEWS | The crescent moon has been sighted in Saudi Arabia.\n\nSee below for key dates:\n- Monday 19th June 2023: 1st Dhul Hijjah 1444\n- Tuesday", "15:48"),
    ], date(2023, 6, 19), True),
    ("Ramadan 1445", date(2024, 3, 10), 9, [
        H("The moon sighting committee continues its observation of the Ramadan crescent, despite the difficulty of sighting it in these conditions.", "14:50"),
        H("Images from the various locations within the Kingdom of Saudi Arabia where the moon sighting locations are based. \n\nFollow our update very shortly on the announ", "14:59"),
        H("Tumair News: \n\nUnable to sight the crescent moon of Ramadan at the Tumair Observatory.", "15:06"),
        H("BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia.\nTherefore, Ramadhān 1445 will begin tonight.\n\nMay Allāh ﷻ accept our siyām, qiyām & acts of ", "15:08"),
    ], date(2024, 3, 11), True),
    ("Shawwal 1445", date(2024, 4, 8), 10, [
        H("As per the predictions of astronomers, it is very likely for this #Ramadan to be 30 days.\n\nHowever, as per the sunnah of the Prophet ﷺ, an attempt will be made ", "08:54"),
        H("Preparations in Tumair to sight the Shawwal crescent.\n\nAnnouncement to follow in just over 1 hour!", "14:14"),
        H('The observer "Abdullah Al-Khudairi":\n\n"It\'s difficult to sight the Shawwal crescent due to the clouds."', "15:00"),
        H("BREAKING NEWS | The crescent moon was NOT sighted in Saudi Arabia. Therefore, Eid Al Fitr will be celebrated on Wednesday, 10th April 2024.\n\nMay Allāh ﷻ allow u", "15:12"),
    ], date(2024, 4, 10), False),
    ("Dhul Hijjah 1445", date(2024, 6, 6), 12, [
        H("Current Update: Moon Sighting \n\nThe cloud cover was increasing in the sky over the Tumair Observatory.\n\nClouds were covering the sky over Tumair, making it diff", "15:51"),
        H("NEWS: \n\nThe Dhul-Hijjah crescent could not be sighted in Sudair and Tumair. \n\nAwaiting results from the other observatories in the Kingdom.", "15:58"),
        H("The Moon has NOT been sighted as of yet in the Kingdom Of Saudi Arabia. \n\nThe Official Announcement is due to follow shortly.", "16:07"),
        H("Moon Sighting Update:\n\nScenarios for determining Eid Ul Adha in Saudi Arabia:\n\n1) If the sighting of the Dhul Hijjah crescent is confirmed this evening, Eid Ul ", "16:20"),
        H("BREAKING | The crescent moon has been sighted in Saudi Arabia. Dhul Hijjah 1445 (2024) has commenced. #Hajj #HaramainInfo", "16:27"),
    ], date(2024, 6, 7), True),
    ("Ramadan 1446", date(2025, 2, 28), 9, [
        H("BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia. Therefore, Ramadhān 1446 will begin tonight.", "15:00"),
    ], date(2025, 3, 1), True),
    ("Shawwal 1446", date(2025, 3, 29), 10, [
        H("BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia. #EidAlFitr will be celebrated on Sunday, 30th March 2025.\n\nMay Allāh accept our siyām, qiyām", "15:13"),
    ], date(2025, 3, 30), True),
    ("Dhul Hijjah 1446", date(2025, 5, 27), 12, [
        H("BREAKING NEWS: The crescent moon has been sighted in Saudi Arabia — Dhul Hijjah 1446 begins tonight.\n\n*Day of ‘Arafah: 5 June 2025*\n*Eid Al-Adha: 6 June 2025*\n\n", "15:40"),
    ], date(2025, 5, 28), True),
    ("Ramadan 1447", date(2026, 2, 17), 9, [
        N("#PTVNewsTonight | Ramadan to officially begin on Feb. 19 following no sighting of Shawwal crescent moon tonigh", "PTV News"),
        N("BREAKING: Moon not sighted! Ramadan will begin on Thursday, February 19, 2026, as announced by the Bangsamoro", "Bangsamoro"),
        N("Birmingham mosque announces Ramadan 2026 date in line with Saudi moonsighting", "Birmingham Live"),
        N("Crescent moon sighting tonight to officially mark start of Ramadan", "Times Kuwait"),
        H("BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia. Therefore, Ramadhān 1447 will begin tonight.", "14:54"),
    ], date(2026, 2, 18), True),
    ("Shawwal 1447", date(2026, 3, 18), 10, [
        N('"Weather is not clear": Saudi Arabia gives update on Eid Al Fitr 2026 day', "Legit.ng"),
        N("Eid 2026 Moon Sighting in India, Saudi Arabia and UAE: Is Eid Ul Fitr on March 20 or 21? Check expected d", "The Times of India"),
        N("Eid 2026 Moon Sighting in Saudi Arabia Today: Live Updates", "ummid.com"),
        H("BREAKING NEWS | The crescent moon has NOT been sighted in Saudi Arabia. Therefore, #EidAlFitr will be celebrated on Friday, 20th March 2026.", "15:06"),
    ], date(2026, 3, 20), False),
    # Haramain's result post for this evening did not come up in X search, so
    # this one is decided by news headlines alone (two outlets must agree).
    ("Dhul Hijjah 1447 (news only)", date(2026, 5, 17), 12, [
        H("The Supreme Court calls upon all Muslims across the Kingdom to look out for the sighting of the crescent moon of the month of Dhul Hijjah.", "15:13"),
        H("The Crescent Sighting Committee is holding its meeting regarding the sighting of the Dhul Hijjah crescent.", "15:18"),
        N("Bakrid 2026: Eid al-Adha to be celebrated in India on May 28, announces Jama Masjid Shahi Imam", "India TV News"),
        N("Dhul Hijjah moon sighted in Pakistan, Eid Al-Adha to be observed on May 27", "Arab News PK"),
        N("Arafat Day on Tuesday, May 26 and Eid Al-Adha on May 27", "Saudi Gazette"),
        N("Crescent moon sighted in Saudi Arabia, Eid Al Adha date revealed", "Gulf News"),
    ], date(2026, 5, 18), True),
]


def run():
    fails = 0
    for name, watch, target, posts, want_start, want_seen in EVENINGS:
        result, decided_at = None, None
        for i in range(1, len(posts) + 1):
            d = decide(posts[:i], watch, target)
            if d and not result:
                result, decided_at = d, i
        last = len(posts)
        ok = (result is not None and result["start"] == want_start.isoformat()
              and result["seen"] == want_seen and decided_at == last)
        # The rule must not decide before the final post on any evening
        # (progress updates and other countries' news must never decide it).
        tag = "PASS" if ok else "FAIL"
        fails += not ok
        got = f"{result['start']} {'seen' if result['seen'] else 'not seen'} via {result['basis']} after post {decided_at}/{last}" if result else "no decision"
        print(f"{tag}  {name:28s} want {want_start} {'seen' if want_seen else 'not seen':8s} got {got}")
    # A real Saudi result headline alone (one outlet) must not decide.
    single = decide([N("Eid Al-Fitr to be celebrated on Friday in Saudi Arabia after Shawwal moon not sighted", "Arab News")],
                    date(2026, 3, 18), 10)
    print(("PASS" if single is None else "FAIL") + "  one news outlet alone does not decide")
    fails += single is not None
    pair = decide([N("Eid Al-Fitr to be celebrated on Friday in Saudi Arabia after Shawwal moon not sighted", "Arab News"),
                   N("Saudi Arabia announces Eid Al-Fitr on Friday, March 20", "Saudi Gazette")], date(2026, 3, 18), 10)
    ok = pair is not None and pair["start"] == "2026-03-20" and not pair["seen"]
    print(("PASS" if ok else "FAIL") + "  two Saudi outlets agreeing decide (Eid 2026 headlines)")
    fails += not ok
    clash = decide([H("BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia. Therefore, Ramadhān 1447 will begin tonight.", ""),
                    N("Saudi Arabia: Ramadan crescent not sighted, fasting begins Thursday", "Arab News"),
                    N("Ramadan moon not sighted in Saudi Arabia; Ramadan to begin Thursday", "Saudi Gazette")], date(2026, 2, 17), 9)
    print(("PASS" if clash is None else "FAIL") + "  sources that disagree do not decide")
    fails += clash is not None
    fails += telegram_checks()
    fails += local_checks()
    print(f"\n{'ALL PASS' if not fails else f'{fails} FAILED'}")
    return 1 if fails else 0


def telegram_checks() -> int:
    """Plan B: the owner's Telegram answer rewrites moon.json — offline, nothing sent or pushed."""
    import moonwatch as mw
    import tempfile
    os.environ["MOONWATCH_NO_PUSH"] = "1"
    os.environ["MOONWATCH_NO_TELEGRAM"] = "1"
    os.environ["TELEGRAM_CHAT_ID"] = "555"
    real_file = mw.MOON_FILE
    mw.MOON_FILE = os.path.join(tempfile.mkdtemp(), "moon.json")
    fails = 0
    try:
        w = date(2027, 2, 7)
        state = {"schema": 1, "months": {"1448-09": {"start": "2027-02-08", "seen": True, "watch_evening": "2027-02-07",
                                                     "basis": "trusted account", "sources": []}},
                 "telegram": {"key": "1448-09", "target": 9, "year": 1448, "watch_evening": "2027-02-07",
                              "sent_unix": 100, "listen_until": "2027-02-08T04:00:00Z", "done": False}}
        cb = lambda chat, data: {"update_id": 1, "callback_query": {"id": "c", "data": data,
                                                                    "message": {"date": 100, "chat": {"id": chat}}}}
        msg = lambda chat, text, when=200: {"update_id": 2, "message": {"date": when, "text": text, "chat": {"id": chat}}}
        checks = [
            ("button from the owner is read", mw._parse_answer(cb(555, "mw|1448-09|notseen"), "1448-09")[0] == "notseen"),
            ("button from someone else is ignored", mw._parse_answer(cb(999, "mw|1448-09|notseen"), "1448-09")[0] is None),
            ("button for another month is ignored", mw._parse_answer(cb(555, "mw|1448-10|seen"), "1448-09")[0] is None),
            ("a typed 'Not seen' is read", mw._parse_answer(msg(555, "Not seen."), "1448-09")[0] == "notseen"),
            ("a typed message from someone else is ignored", mw._parse_answer(msg(999, "seen"), "1448-09")[0] is None),
        ]
        mw.apply_owner_answer(state, "notseen")
        e = state["months"]["1448-09"]
        checks.append(("'not seen' moves the start to the day after next",
                       e["start"] == "2027-02-09" and e["seen"] is False and "owner" in e["basis"]))
        mw.apply_owner_answer(state, "seen")
        checks.append(("'seen' moves it back to the next day", state["months"]["1448-09"]["start"] == "2027-02-08"))
        mw.apply_owner_answer(state, "ok")
        checks.append(("'that's right' confirms but keeps listening (you can change your mind)",
                       "confirmed_utc" in state["months"]["1448-09"] and state["telegram"]["done"] is False))
        state["months"]["1448-09"] = {"start": "2027-02-09", "seen": False, "watch_evening": "2027-02-07",
                                      "basis": "default: no announcement found, 30 days completed", "sources": []}
        mw.apply_owner_answer(state, "ok")
        checks.append(("'that's right' never turns a guess into a result",
                       state["months"]["1448-09"]["basis"].startswith("default")))
        cbm = {"update_id": 3, "callback_query": {"id": "c", "data": "mw|1448-09|seen",
                                                  "message": {"date": 100, "message_id": 7, "chat": {"id": 555}}}}
        checks.append(("a button on an older message is ignored", mw._parse_answer(cbm, "1448-09", 8)[0] is None))
        checks.append(("a button on the latest message counts", mw._parse_answer(cbm, "1448-09", 7)[0] == "seen"))
        for name, ok in checks:
            print(("PASS" if ok else "FAIL") + "  telegram: " + name)
            fails += not ok
    finally:
        mw.MOON_FILE = real_file
        for k in ("MOONWATCH_NO_PUSH", "MOONWATCH_NO_TELEGRAM", "TELEGRAM_CHAT_ID"):
            os.environ.pop(k, None)
    return fails


def _ics(*events):
    out = ["BEGIN:VCALENDAR"]
    for d, summary in events:
        out += ["BEGIN:VEVENT", f"DTSTART;VALUE=DATE:{d:%Y%m%d}", f"SUMMARY:{summary}", "END:VEVENT"]
    return "\r\n".join(out + ["END:VCALENDAR"])


def local_checks():
    """Local moon sighting (UK units): the earlier of Morocco's date and the UK naked-eye date."""
    import moonwatch as mw
    from datetime import datetime, timezone
    at = lambda d, h, m=0: datetime(d.year, d.month, d.day, h, m, tzinfo=timezone.utc)
    checks = []
    E = date(2026, 2, 17)                                  # Ramadan 1447: Saudi evening
    # Feed excerpts in the New Crescent Society's own wording (from its calendar).
    seen_next = _ics((date(2026, 2, 17), "29 Sha'ban 1447"), (date(2026, 2, 18), "30 Sha'ban 1447"),
                     (date(2026, 2, 19), "1 Ramadan 1447 • Month Begins"))
    uk = mw.parse_uk(seen_next, E, 9)
    checks.append(("UK: '30 Sha'ban' then '1 Ramadan' = not seen on the 17th, begins the 19th",
                   uk and uk["start"] == "2026-02-19" and uk["seen"] is False and uk["watch_evening"] == "2026-02-17"))
    thirty_only = _ics((date(2026, 2, 17), "29 Sha'ban 1447 • Moon Sighting"), (date(2026, 2, 18), "30 Sha'ban 1447"))
    uk2 = mw.parse_uk(thirty_only, E, 9)
    checks.append(("UK: '30 Sha'ban' alone already gives the start", uk2 and uk2["start"] == "2026-02-19"))
    eid = _ics((date(2024, 4, 9), "29 Ramadan 1445"), (date(2024, 4, 10), "1 Shawwal 1445 • Eid al-Fitr"))
    uk3 = mw.parse_uk(eid, date(2024, 4, 8), 10)
    checks.append(("UK: Eid al-Fitr's own wording is read", uk3 and uk3["start"] == "2024-04-10" and uk3["seen"]))
    checks.append(("UK: nothing confirmed yet = no result",
                   mw.parse_uk(_ics((E, "29 Sha'ban 1447 • Moon Sighting")), E, 9) is None))
    # Morocco headlines.
    mo = [{"outlet": "Morocco World News", "text": "Morocco: Ramadan crescent sighted, fasting begins Thursday"},
          {"outlet": "Hespress English", "text": "Morocco announces Thursday, February 19 as first day of Ramadan"}]
    d = mw.decide_morocco(mo, date(2026, 2, 18), 9)
    checks.append(("Morocco: two outlets agreeing decide", d and d["start"] == "2026-02-19" and d["seen"]))
    checks.append(("Morocco: one outlet alone does not", mw.decide_morocco(mo[:1], date(2026, 2, 18), 9) is None))
    checks.append(("Morocco: 'to conduct moon sighting on Sunday' is not a result",
                   mw.classify_morocco("Eid Al Adha: Morocco to Conduct Dhul-Hijjah Moon Sighting on Sunday",
                                       date(2026, 5, 16), 12) is None))
    checks.append(("Morocco: Saudi news is not Morocco's",
                   mw.classify_morocco("Saudi Arabia Will Celebrate Eid Al Adha on May 27", date(2026, 5, 17), 12) is None))
    # The rule and its timing.
    r = lambda start, ev, seen: {"start": start, "seen": seen, "watch_evening": ev, "basis": "x"}
    early = r("2026-02-18", "2026-02-17", True)
    checks.append(("seen on the first evening decides at once (nothing can be earlier)",
                   (mw.local_decide(early, None, E, at(E, 19)) or {}).get("start") == "2026-02-18"))
    late = r("2026-02-19", "2026-02-17", False)
    checks.append(("'not seen' from one source waits for the other before 22:30 UTC",
                   mw.local_decide(late, None, E, at(E, 21)) is None))
    checks.append(("...and decides once 22:30 UTC passes with nothing from the other",
                   (mw.local_decide(late, None, E, at(E, 22, 31)) or {}).get("start") == "2026-02-19"))
    both = mw.local_decide(r("2026-02-20", "2026-02-18", False), r("2026-02-19", "2026-02-18", True), E, at(E, 20))
    checks.append(("both known: the earlier start wins", both and both["start"] == "2026-02-19"))
    same = mw.local_decide(r("2026-02-19", "2026-02-18", True), r("2026-02-19", "2026-02-18", True), E, at(E, 20))
    checks.append(("both agree: says so", same and "agree" in same["basis"]))
    # Owner's Telegram buttons for the local result.
    cb = lambda data, mid: {"update_id": 1, "callback_query": {"id": "c", "data": data,
                                                              "message": {"message_id": mid, "chat": {"id": 555}}}}
    os.environ["TELEGRAM_CHAT_ID"] = "555"
    try:
        checks.append(("local button: a day counts", mw._parse_local_answer(cb("ml|1448-09|2027-02-08", 9), "1448-09", 9)[0] == "2027-02-08"))
        checks.append(("local button: an older message is ignored", mw._parse_local_answer(cb("ml|1448-09|ok", 8), "1448-09", 9)[0] is None))
        checks.append(("local button: a Saudi button is not a local answer", mw._parse_local_answer(cb("mw|1448-09|seen", 9), "1448-09", 9)[0] is None))
    finally:
        os.environ.pop("TELEGRAM_CHAT_ID", None)
    fails = 0
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + "  local: " + name)
        fails += not ok
    return fails


if __name__ == "__main__":
    sys.exit(run())
