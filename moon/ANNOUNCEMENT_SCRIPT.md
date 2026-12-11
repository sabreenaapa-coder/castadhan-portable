# Moon announcement — recording script (v2, Dec 2026)

**What changed from v1.** The unit no longer says "the moon has been sighted"
in its own voice. It reports whose decision it is following, says the date, and
(v3, 11 Dec 2026) says "tomorrow" too and repeats the main sentence:

> As-salamu alaikum. Please listen carefully. We have an important announcement.
> Saudi Arabia has announced that Ramadan begins tomorrow, on Monday, the eighth of
> February. I repeat, Saudi Arabia has announced that Ramadan begins tomorrow, on
> Monday, the eighth of February. May Allah allow us to reach Ramadan, and accept
> our fasting and prayers.

Because the date changes every year, the unit builds each announcement from
short pieces. That's **22 recordings**: 19 phrases and 3 lists. They are
recorded once and work every year.

Calculated dates and the Umm al-Qura fallback are never spoken; the dashboard
shows them as "Expected".

## How to record

- Use a quiet room and a phone voice-memo app, held about a hand's width away.
- Use the same reader, room and distance for all 22, so the pieces sound like one voice.
- Speak slowly and calmly, as for an announcement in the masjid.
- Leave about a second of silence at the start and end of each recording.
- Phrases marked *(carries on into the date)* should sound unfinished, as if
  the date follows straight after.
- For the three **lists**, leave a clear one-second pause between items. I'll
  cut them apart and check each piece by transcribing it.
- Send the files with the names below; any format is fine. I'll level them to
  match the adhan and the dua.

## A. Opening and closings (every unit)

**1. `moon_intro`**
> As-salamu alaikum. Please listen carefully. We have an important announcement.

**2. `moon_ramadan_close`**
> May Allah allow us to reach Ramadan, and accept our fasting and prayers.

**3. `moon_eid_fitr_close`**
> Eid Mubarak. Taqabbal Allahu minna wa minkum.

**4. `moon_dhulhijjah_close`**
> May Allah accept the Hajj of the pilgrims, and our good deeds in these blessed days.

## B. Saudi Arabia (the default setting)

**5. `moon_saudi_ramadan_begins_on`** *(carries on into the date)*
> Saudi Arabia has announced that Ramadan begins on…

**6. `moon_saudi_eid_fitr_is_on`** *(carries on into the date)*
> Saudi Arabia has announced that Eid al-Fitr is on…

**7. `moon_saudi_dhulhijjah_begins_on`** *(carries on into the date)*
> Saudi Arabia has announced that the month of Dhul Hijjah begins on…

## C. Dhul Hijjah dates (every unit)

**8. `moon_arafah_is_on`** *(carries on into the date)*
> The Day of Arafah is on…

**9. `moon_eid_adha_is_on`** *(carries on into the date)*
> …and Eid al-Adha is on…

## D. Local moon sighting setting (UK units only)

**10. `moon_announced_ramadan_begins_on`** *(carries on into the date)*
> It has been announced that Ramadan begins on…

**11. `moon_announced_eid_fitr_is_on`** *(carries on into the date)*
> It has been announced that Eid al-Fitr is on…

**12. `moon_announced_dhulhijjah_begins_on`** *(carries on into the date)*
> It has been announced that the month of Dhul Hijjah begins on…

## E. Comparison, for UK units on the Saudi setting

Played later that evening, when the UK local moon sighting result arrives.

**13. `moon_local_agrees_ramadan_begins_on`** *(carries on into the date)*
> Local moon sighting in the UK agrees: Ramadan begins on…

**14. `moon_local_agrees_eid_fitr_is_on`** *(carries on into the date)*
> Local moon sighting in the UK agrees: Eid al-Fitr is on…

**15. `moon_local_agrees_dhulhijjah_begins_on`** *(carries on into the date)*
> Local moon sighting in the UK agrees: the month of Dhul Hijjah begins on…

**16. `moon_local_differs_ramadan_begins_on`** *(carries on into the date)*
> Local moon sighting in the UK has found that Ramadan begins on…

**17. `moon_local_differs_eid_fitr_is_on`** *(carries on into the date)*
> Local moon sighting in the UK has found that Eid al-Fitr is on…

**18. `moon_local_differs_dhulhijjah_begins_on`** *(carries on into the date)*
> Local moon sighting in the UK has found that the month of Dhul Hijjah begins on…

**19. `moon_switch_to_local`**
> If you wish to follow local moon sighting instead of Saudi Arabia, you can
> change this using the control panel on your phone or laptop.

## F. The three lists

Read each item as if it sits in the middle of "…begins on **Monday**, **the
eighth**, **of February**." Keep the weekdays and the numbers level, as if more
is coming. Let each month fall, because it ends the date.

**20. `moon_list_weekdays`**: one recording, seven items
> Monday … Tuesday … Wednesday … Thursday … Friday … Saturday … Sunday

**21. `moon_list_ordinals`**: one recording, 31 items
> the first … the second … the third … the fourth … the fifth … the sixth …
> the seventh … the eighth … the ninth … the tenth … the eleventh … the twelfth …
> the thirteenth … the fourteenth … the fifteenth … the sixteenth …
> the seventeenth … the eighteenth … the nineteenth … the twentieth …
> the twenty-first … the twenty-second … the twenty-third … the twenty-fourth …
> the twenty-fifth … the twenty-sixth … the twenty-seventh … the twenty-eighth …
> the twenty-ninth … the thirtieth … the thirty-first

**22. `moon_list_months`**: one recording, 12 items
> of January … of February … of March … of April … of May … of June … of July …
> of August … of September … of October … of November … of December

## G. Tomorrow, and the repeat (v3 — owner request, 11 Dec 2026)

The first message (or the only one) is said twice, in case it is missed the first
time, and it says *tomorrow* as well as the date. The openings in B and D end in
"on", so these six are the same openings without it. The unit picks *today*,
*tomorrow* or *the day after tomorrow* on each play from that day's date, so a
Saturday announcement for Monday says "the day after tomorrow" on Saturday and
"tomorrow" on Sunday. Further ahead than that, it uses the B/D openings as now.
The text to give the voice generator is in `moon/ANNOUNCEMENT_LINES_v3.txt`
(same order as below; same voice and settings as the first 69).

**23. `moon_saudi_ramadan_begins`** *(carries on)*
> Saudi Arabia has announced that Ramadan begins…

**24. `moon_saudi_eid_fitr_is`** *(carries on)*
> Saudi Arabia has announced that Eid al-Fitr is…

**25. `moon_saudi_dhulhijjah_begins`** *(carries on)*
> Saudi Arabia has announced that the month of Dhul Hijjah begins…

**26. `moon_announced_ramadan_begins`** *(carries on)*
> It has been announced that Ramadan begins…

**27. `moon_announced_eid_fitr_is`** *(carries on)*
> It has been announced that Eid al-Fitr is…

**28. `moon_announced_dhulhijjah_begins`** *(carries on)*
> It has been announced that the month of Dhul Hijjah begins…

**29. `moon_tomorrow_on`** *(carries on into the date)*
> …tomorrow, on…

**30. `moon_day_after_tomorrow_on`** *(carries on into the date)*
> …the day after tomorrow, on…

**31. `moon_today_on`** *(carries on into the date)*
> …today, on…

**32. `moon_i_repeat`**
> I repeat,

The comparison sentences (E) stay as they are and are not repeated.

## How the pieces join (examples)

- **Saudi, Ramadan, the day before (v3):** 1 + 23 + 29 + *Monday* + *the eighth* + *of February*
  + 32 + 23 + 29 + *Monday* + *the eighth* + *of February* + 2
- **Saudi, Eid al-Fitr, local differs (v3):** 1 + 24 + 29 + *date* + 32 + 24 + 29 + *date*
  + 16 + *Wednesday* + *the tenth* + *of March* + 19 + 3
- **Dhul Hijjah, Saudi (v3):** 1 + 25 + 29 + *date* + 8 + *date* + 9 + *date*
  + 32 + 25 + 29 + *date* + 8 + *date* + 9 + *date* + 4 (all three dates repeated)
- **Saudi, Ramadan (v2, before the repeat):** 1 + 5 + *Monday* + *the eighth* + *of February* + 2
- **Local sighting, Eid al-Fitr:** 1 + 11 + *Tuesday* + *the ninth* + *of March* + 3
- **Dhul Hijjah (Saudi):** 1 + 7 + *date* + 8 + *date* + 9 + *date* + 4
  (Arafah is the 9th and Eid al-Adha the 10th of Dhul Hijjah.)
- **Comparison, agrees:** 13 + *Monday* + *the eighth* + *of February*
- **Comparison, differs:** 16 + *Tuesday* + *the ninth* + *of February* + 19

## When it plays (owner decisions, 11 Dec 2026; built in v1.16.24)

- **As soon as the result reaches the unit, at any hour**, even after 22:00. It cuts
  in on dhikr, Quran or other content, but never on an adhan:
  - If an adhan is due within 5 minutes, it plays first, provided it can finish 60 s
    before the adhan.
  - If there isn't time to finish first, or an adhan is playing, it waits for the adhan,
    its dua and (on Eid evenings) the takbeeraat to finish.
- **Then every hour, and just before the Maghrib and Isha adhans** that come after it.
  Repeats steer clear of other scheduled audio.
- **Until 22:00**, or until just before the Isha adhan when Isha is later than 22:00
  (that is the last play).
  - An hourly play within 20 minutes of another play or an adhan is skipped.
  - No repeats between the cut-off and 08:00.
- **Every day up to the day before the start** gets these plays. For example, "not
  seen" on Saturday means Ramadan on Monday, so Sunday (the first taraweeh) gets them too.
  News on the first day itself plays once.
- **Units with "silence everything at night"**: a play that arrives during quiet hours
  waits until they end.
- **Every repeat is the full message.** When the UK local result arrives (UK units
  on the Saudi setting), or a correction, it starts again with the new message.
- **Never at the suhoor alarm.** A calculated date or a "no announcement found"
  default is never spoken; the dashboard shows it as **Expected**.

The six v1 clips (`moon_*_seen` / `moon_*_not_seen`) stay in the repo for units
still on v1.16.22–23; v1.16.24 uses only these pieces.

## H. Re-recorded in v1.16.26

"Eid al-Fitr" was heard as "fithar", so the six lines that say it were re-recorded saying **Eid ul-Fitr** (pieces 6, 11, 14, 17, 24, 27; the lines are in `ANNOUNCEMENT_LINES_v4_fitr.txt`). "Eid Mubarak" in piece 3 was re-recorded too; "Taqabbal Allahu minna wa minkum" is the original take. Units already holding the old recordings fetch the new ones (checked by MD5 in `_MOON_PIECE_MD5`). The pause before each weekday is now 0.3 s.

## I. Not sighted in Saudi Arabia (v1.16.27)

When Saudi Arabia announces that the crescent was **not** sighted (`seen: false` on a real result), Saudi-setting units say why the date is the later one:

**33. `moon_notseen_ramadan_begins`**
> The new moon was not sighted in Saudi Arabia, therefore Ramadan will begin…

**34. `moon_notseen_eid_fitr_is`**
> The new moon was not sighted in Saudi Arabia, therefore Eid ul-Fitr will be…

**35. `moon_notseen_dhulhijjah_begins`**
> The new moon was not sighted in Saudi Arabia, therefore the month of Dhul Hijjah will begin…

Each joins onto 29/30/31 ("the day after tomorrow, on" / "tomorrow, on" / "today, on") and the date, and is said twice. If none of those fits, the plain Saudi wording is used. Households on local moon sighting hear nothing until their own result: a local month can start a day after Saudi's, so Saudi's "not sighted" date may not be theirs. An assumed "not seen" (no result by the deadline) stays silent, as before.

Also from v1.16.27: on the Saudi setting, the UK local-sighting line only follows Saudi news. Once the Saudi date has passed, a later local date is not announced again (it was in every earlier announcement), so nothing plays just after midnight.
