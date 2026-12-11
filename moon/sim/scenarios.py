from datetime import date, timedelta

R29 = date(2027, 2, 6)     # Sat — Saudi 29 Sha'ban 1448 (Umm al-Qura; conjunction after sunset → likely not seen)
S29 = date(2027, 3, 8)     # Mon — 29 Ramadan if Ramadan began Mon 8 Feb
D29 = date(2027, 5, 6)     # Thu — 29 Dhul Qa'dah (assumed)
RAMADAN_ON_FILE = {"1448-09": {"start": "2027-02-08", "seen": False, "watch_evening": "2027-02-06",
                               "basis": "trusted account", "sources": []}}


def build(P, at, Scenario):
    prep = lambda d: P("tg", at(d, "14:20"), "Preparations to sight the crescent have started in Saudi Arabia. "
                                             "Watch this space for latest updates!")
    precall = lambda d: [P("rss", at(d, "09:00", -1) + timedelta(hours=6),
                           "Saudi Supreme Court calls on Muslims to sight the crescent moon on Saturday evening"),
                         P("tg", at(d, "15:00", -1), "The Supreme Court in Saudi Arabia calls on Muslims to look out "
                                                     "for the crescent moon tomorrow evening.")]
    R_SEEN = lambda d, t="15:00", kind="tg": P(kind, at(d, t), "BREAKING NEWS | The crescent moon has been sighted in "
                                               "Saudi Arabia. Therefore, Ramadhān 1448 will begin tonight.")
    R_NOT = lambda d, t="15:10", kind="tg": P(kind, at(d, t), "NEWS | The crescent moon has NOT been sighted in Saudi "
                                              "Arabia. Subsequently, #Ramadan will commence on Monday, 8th February 2027.")
    news_seen = lambda d, t1="15:40", t2="16:10": [
        P("rss", at(d, t1), "Saudi Arabia announces Ramadan begins Sunday after crescent sighted", "Arab News", False),
        P("gnews", at(d, t2), "Ramadan crescent sighted, fasting begins Sunday", "Saudi Gazette", False)]
    news_not = lambda d: [
        P("rss", at(d, "15:40"), "Ramadan crescent not sighted in Saudi Arabia; fasting begins Monday", "Arab News", False),
        P("gnews", at(d, "16:10"), "Saudi Arabia: Ramadan moon not sighted, Ramadan to begin Monday", "Saudi Gazette", False)]

    S = []
    S.append(Scenario("01 Ramadan, seen, everything normal, you tap 'That's right'", R29, 9, True,
                      posts=[prep(R29), R_SEEN(R29)] + news_seen(R29), owner=[(at(R29, "15:30"), "ok")]))
    S.append(Scenario("02 Ramadan, NOT seen, everything normal, you don't reply", R29, 9, False,
                      posts=[prep(R29), R_NOT(R29)] + news_not(R29)))
    S.append(Scenario("03 Ramadan, seen, Telegram page and X both down — news only", R29, 9, True,
                      posts=news_seen(R29)))
    S.append(Scenario("04 Ramadan, seen, only ONE news outlet reports it; you tap 'Seen' at 20:45", R29, 9, True,
                      posts=[prep(R29)] + news_seen(R29)[:1], owner=[(at(R29, "20:45"), "seen")]))
    S.append(Scenario("05 Same as 04 but you're asleep and never reply", R29, 9, True,
                      posts=[prep(R29)] + news_seen(R29)[:1]))
    S.append(Scenario("06 Every source down all evening; you tap 'Not seen' at 21:30", R29, 9, False,
                      all_down=True, owner=[(at(R29, "21:30"), "notseen")]))
    S.append(Scenario("07 Every source down all evening; you don't reply", R29, 9, True, all_down=True))
    S.append(Scenario("08 Conflict: Haramain says SEEN, two outlets misreport 'not seen'; you tap 'Seen' 20:40", R29, 9, True,
                      posts=[R_SEEN(R29)] + news_not(R29), owner=[(at(R29, "20:40"), "seen")]))
    S.append(Scenario("09 AlAdhan one day AHEAD (as in May 2026); Saudi says NOT seen on its real 29th", R29, 9, False,
                      aladhan_offset=+1, posts=precall(R29) + [prep(R29), R_NOT(R29)] + news_not(R29)))
    S.append(Scenario("10 Same as 09 and you tap 'That's right' on the first message", R29, 9, False,
                      aladhan_offset=+1, posts=precall(R29) + [prep(R29), R_NOT(R29)] + news_not(R29),
                      owner=[(at(R29 - timedelta(days=1), "20:50"), "ok")]))
    S.append(Scenario("11 AlAdhan one day BEHIND; Saudi says seen", R29, 9, True,
                      aladhan_offset=-1, posts=[prep(R29), R_SEEN(R29)] + news_seen(R29)))
    S.append(Scenario("12 AlAdhan one day BEHIND; only one outlet reports 'not seen' on the real 29th", R29, 9, False,
                      aladhan_offset=-1, posts=[prep(R29)] + news_not(R29)[:1]))
    S.append(Scenario("13 GitHub drops the 13:17 start; seen at 15:00", R29, 9, True,
                      posts=[prep(R29), R_SEEN(R29)], dropped={(R29, "13:17")}))
    S.append(Scenario("14 GitHub starts 13:17 two hours late; seen at 15:00", R29, 9, True,
                      posts=[prep(R29), R_SEEN(R29)], delays={(R29, "13:17"): 120}))
    S.append(Scenario("15 NO Telegram secrets (today's setup); seen, normal", R29, 9, True,
                      posts=[prep(R29), R_SEEN(R29)] + news_seen(R29), tg_secrets=False))
    S.append(Scenario("16 NO Telegram secrets; only one outlet", R29, 9, True,
                      posts=[prep(R29)] + news_seen(R29)[:1], tg_secrets=False))
    S.append(Scenario("17 Announcement unusually late (19:40 UTC)", R29, 9, True,
                      posts=[prep(R29), R_SEEN(R29, "19:40")]))
    S.append(Scenario("18 You tap 'That's right', then change your mind and tap 'Not seen'", R29, 9, False,
                      posts=[prep(R29), R_SEEN(R29)], owner=[(at(R29, "15:30"), "ok"), (at(R29, "17:00"), "notseen")]))
    S.append(Scenario("19 Wrong result, you only see it at 05:00 next morning and tap 'Not seen'", R29, 9, False,
                      posts=[R_SEEN(R29)], owner=[(at(R29, "05:00", 1), "notseen")]))
    S.append(Scenario("20 You tap 'Seen' twice (double tap)", R29, 9, True,
                      posts=[prep(R29)] + news_seen(R29)[:1], owner=[(at(R29, "20:40"), "seen"), (at(R29, "20:41"), "seen")]))

    E_SEEN = P("tg", at(S29, "15:13"), "BREAKING NEWS | The crescent moon has been sighted in Saudi Arabia. "
                                       "#EidAlFitr will be celebrated on Tuesday, 9th March 2027.")
    E_NOT = P("tg", at(S29, "15:12"), "BREAKING NEWS | The crescent moon was NOT sighted in Saudi Arabia. "
                                      "Therefore, Eid Al Fitr will be celebrated on Wednesday, 10th March 2027.")
    S.append(Scenario("21 Eid al-Fitr, seen (Ramadan 29 days)", S29, 10, True, posts=[E_SEEN], initial=RAMADAN_ON_FILE))
    S.append(Scenario("22 Eid al-Fitr, NOT seen (Ramadan 30 days)", S29, 10, False, posts=[E_NOT], initial=RAMADAN_ON_FILE))
    S.append(Scenario("23 Eid al-Fitr: every source down, you're asleep (Eid actually seen)", S29, 10, True,
                      all_down=True, initial=RAMADAN_ON_FILE))

    DH_SEEN = P("tg", at(D29, "15:40"), "BREAKING NEWS: The crescent moon has been sighted in Saudi Arabia — Dhul Hijjah "
                                        "1448 begins tonight. Day of 'Arafah: 15 May 2027. Eid Al-Adha: 16 May 2027")
    DH_NOT = P("tg", at(D29, "16:00"), "NEWS | The crescent moon has NOT been sighted in Saudi Arabia. Therefore, "
                                       "1st Dhul Hijjah will be Saturday 8th May 2027. Eid Al-Adha: 17 May 2027")
    S.append(Scenario("24 Dhul Hijjah, seen (with Arafah/Eid dates in the post)", D29, 12, True, posts=[DH_SEEN]))
    S.append(Scenario("25 Dhul Hijjah, NOT seen", D29, 12, False, posts=[DH_NOT]))

    # Local moon sighting (UK units): the earlier of Morocco's date and the UK naked-eye date.
    sun, mon, tue = R29 + timedelta(days=1), R29 + timedelta(days=2), R29 + timedelta(days=3)
    MA = lambda d, t, text: [P("ma", at(d, t), text, "Morocco World News", False),
                             P("ma", at(d, t, 0) + timedelta(minutes=25), text.replace("Morocco:", "Morocco announces"),
                               "Hespress English", False)]
    S.append(Scenario("26 Local: UK and Morocco both not seen on Sat → Mon 8 Feb (agrees with Saudi)", R29, 9, False,
                      posts=[prep(R29), R_NOT(R29)] + news_not(R29)
                      + MA(R29, "20:30", "Morocco: Ramadan crescent not sighted, fasting begins Monday"),
                      uk=[(at(R29, "21:40"), sun, "30 Sha'ban 1448")], local_truth=mon))
    S.append(Scenario("27 Local: UK and Morocco look on Sun, neither sees → Tue 9 Feb (differs from Saudi)", R29, 9, False,
                      posts=[prep(R29), R_NOT(R29)] + news_not(R29)
                      + MA(sun, "20:30", "Morocco: Ramadan crescent not sighted, fasting begins Tuesday"),
                      uk=[(at(sun, "21:30"), mon, "30 Sha'ban 1448")], local_truth=tue))
    S.append(Scenario("28 Local: Morocco sees on Sun → Mon 8 Feb; UK calendar only updates next morning", R29, 9, False,
                      posts=[prep(R29), R_NOT(R29)] + news_not(R29)
                      + MA(sun, "20:10", "Morocco: Ramadan crescent sighted, fasting begins Monday"),
                      uk=[(at(mon, "08:30"), mon, "1 Ramadan 1448 • Month Begins")], local_truth=mon))
    S.append(Scenario("29 Local: nothing from UK or Morocco; you tap 'Begins Tue 09 Feb' on Telegram", R29, 9, False,
                      posts=[prep(R29), R_NOT(R29)] + news_not(R29),
                      owner=[(at(sun, "22:45"), "local:" + tue.isoformat())], local_truth=tue))
    return S
