# Moon announcement — recording script (v2, Dec 2026)

**What changed from v1.** The unit no longer says "the moon has been sighted"
in its own voice, and it says the date instead of "tomorrow". It reports whose
decision it is following:

> As-salamu alaikum. Please listen carefully. We have an important announcement.
> Saudi Arabia has announced that Ramadan begins on Monday, the eighth of
> February. May Allah allow us to reach Ramadan, and accept our fasting and prayers.

Because the date changes every year, the unit builds each announcement from
short pieces. That's 15 recordings in total: 12 phrases and 3 lists. They are
recorded once and work every year.

Only a confirmed Saudi announcement is spoken. Calculated dates and the
Umm al-Qura fallback are never spoken; the dashboard shows them as
"Expected".

## How to record

- Use a quiet room and a phone voice-memo app, held about a hand's width away.
- Use the same reader, room and distance for all 15, so the pieces sound like one voice.
- Speak slowly and calmly, as for an announcement in the masjid.
- Leave about a second of silence at the start and end of each recording.
- For the three **lists**, leave a clear one-second pause between items. I'll
  cut them apart and check each piece by transcribing it.
- Send the files with the names below; any format is fine. I'll level them to
  match the adhan and the dua.

## The nine phrases

**1. `moon_intro`**
> As-salamu alaikum. Please listen carefully. We have an important announcement.

**2. `moon_ramadan_begins_on`** *(the voice carries on into the date)*
> Saudi Arabia has announced that Ramadan begins on…

**3. `moon_ramadan_close`**
> May Allah allow us to reach Ramadan, and accept our fasting and prayers.

**4. `moon_eid_fitr_is_on`** *(carries on into the date)*
> Saudi Arabia has announced that Eid al-Fitr is on…

**5. `moon_eid_fitr_close`**
> Eid Mubarak. Taqabbal Allahu minna wa minkum.

**6. `moon_dhulhijjah_begins_on`** *(carries on into the date)*
> Saudi Arabia has announced that the month of Dhul Hijjah begins on…

**7. `moon_arafah_is_on`** *(carries on into the date)*
> The Day of Arafah is on…

**8. `moon_eid_adha_is_on`** *(carries on into the date)*
> …and Eid al-Adha is on…

**9. `moon_dhulhijjah_close`**
> May Allah accept the Hajj of the pilgrims, and our good deeds in these blessed days.

## Three phrases for households that follow a local moon sighting

These units don't follow Saudi Arabia, so they say only that it has been announced.
They use the same opening, closings and date lists as the Saudi phrases.

**13. `moon_announced_ramadan_begins_on`** *(carries on into the date)*
> It has been announced that Ramadan begins on…

**14. `moon_announced_eid_fitr_is_on`** *(carries on into the date)*
> It has been announced that Eid al-Fitr is on…

**15. `moon_announced_dhulhijjah_begins_on`** *(carries on into the date)*
> It has been announced that the month of Dhul Hijjah begins on…

## The three lists

Read each item as if it sits in the middle of "…begins on **Monday**, **the
eighth**, **of February**." Keep the weekdays and the numbers level, as if more
is coming. Let each month fall, because it ends the date.

**10. `moon_list_weekdays`**: one recording, seven items
> Monday … Tuesday … Wednesday … Thursday … Friday … Saturday … Sunday

**11. `moon_list_ordinals`**: one recording, 31 items
> the first … the second … the third … the fourth … the fifth … the sixth …
> the seventh … the eighth … the ninth … the tenth … the eleventh … the twelfth …
> the thirteenth … the fourteenth … the fifteenth … the sixteenth …
> the seventeenth … the eighteenth … the nineteenth … the twentieth …
> the twenty-first … the twenty-second … the twenty-third … the twenty-fourth …
> the twenty-fifth … the twenty-sixth … the twenty-seventh … the twenty-eighth …
> the twenty-ninth … the thirtieth … the thirty-first

**12. `moon_list_months`**: one recording, 12 items
> of January … of February … of March … of April … of May … of June … of July …
> of August … of September … of October … of November … of December

## How the pieces join (examples)

- **Ramadan:** 1 + 2 + *Monday* + *the eighth* + *of February* + 3
- **Eid al-Fitr:** 1 + 4 + *Tuesday* + *the ninth* + *of March* + 5
- **Dhul Hijjah:** 1 + 6 + *date* + 7 + *date* + 8 + *date* + 9
  (Arafah is the 9th and Eid al-Adha the 10th of Dhul Hijjah.)

## When it plays

- As soon as a confirmed Saudi announcement reaches the unit, then again just
  before that evening's Maghrib and Isha adhans.
- During quiet hours the date and schedule update at once, but the unit stays
  silent. It plays after Fajr only if it's still useful: a Ramadan start that
  has already begun is not announced.

The six v1 clips (`moon_*_seen` / `moon_*_not_seen`) stay on the units until
these pieces are recorded and v2 ships. They are retired after that.
