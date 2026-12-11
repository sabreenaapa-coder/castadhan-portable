# Moon announcement: every evening scenario and what the unit does (v1.16.24)

The rules, as the owner set them:
- When a result arrives it plays straight away, at any time of day or night.
- If an adhan is due within 5 minutes, the announcement plays first, provided it can finish 60 seconds before the adhan. Speakers start one after another, so a minute leaves room for the slowest. If an adhan starts while speakers are still being started, the rest are skipped.
- If there isn't time to finish first, or an adhan is already playing, it waits until the adhan has finished, then plays. "Finished" includes the adhan's dua, and on Eid evenings the takbeeraat too.
- After that first play it repeats hourly, and also just before the Maghrib adhan and just before the Isha adhan.
- **Every day up to the day before the start gets these plays.** "Not seen" on Saturday means Ramadan on Monday, so Sunday, the night of the first taraweeh, also gets plays from 08:00 to the cut-off.
- The last play is at 22:00. If Isha is later than 22:00, the last play is the one just before the Isha adhan.
- Nothing plays at suhoor.
- News that arrives on the first day itself (after midnight) plays once only.
- Hourly repeats never run between the cut-off and 08:00. Only the on-arrival play happens at night.
- On a unit with "silence everything at night" switched on, a play that arrives during quiet hours waits until they end.

Each of the 33 scenarios below was run through the unit's real code on a simulated clock, with a real-shaped day. That day includes:
- the adhan with its dua, plus takbeeraat on Eid evenings
- evening dhikr 30 minutes after Maghrib
- the end-of-time warnings
- on Fridays, the 30 minutes of Friday content that ends at Maghrib

The runner is `moon/sim/unit_scenarios.py`, and the sanity suite runs it (`moon-announcement-every-scenario`, CRITICAL).

On every scenario the runner also checks two things:
- the announcement never overlaps an adhan, its dua, takbeeraat or twilight;
- the log never fills with repeated warnings.

Winter test day: Maghrib 16:58, Isha 18:35, evening dhikr 17:28–17:54.

| # | Situation | Plays at | Result |
|---|---|---|---|
| 01 | Saudi result at the usual time (15:20) | 15:20, 16:20, 16:56 (before Maghrib), 17:20, 18:33 (before Isha), 19:20, 20:20, 21:20 | ✅ |
| 02 | Arrives 4 min before Maghrib | 16:54 (before the adhan), 18:33, 19:54, 20:54, 21:54 | ✅ |
| 03 | Arrives 30 s before Maghrib (no time to finish first) | 17:02 (after adhan + dua), 18:02, 18:33, 19:02, 20:02, 21:02 | ✅ |
| 04 | Arrives while the Maghrib adhan is playing | 17:02 (waits for adhan + dua), then as 03 | ✅ |
| 05 | Arrives during evening dhikr | 17:40 at once (**interrupts the dhikr**), 18:33, 19:40, 20:40, 21:40 | ✅ ❓ |
| 06 | Arrives 21:30 | 21:30 only | ✅ |
| 07 | Arrives 22:00 exactly | 22:00 only | ✅ |
| 08 | Arrives 23:15 (late) | 23:15 only that night (the next day's plays are shown in 20b) | ✅ |
| 09 | Arrives 03:10, start two days later | 03:10 at once, then hourly from 08:10, before Maghrib and Isha, last 21:10 | ✅ |
| 10 | Arrives 00:30 on the first day itself | 00:30 only | ✅ |
| 11 | UK unit (Saudi setting), local result differs at 21:10 | Saudi message all evening, then at 21:10 the full message with "Local moon sighting in the UK has found… You can change this in the control panel." | ✅ |
| 12 | UK local result agrees at 20:45 | Full message with "Local moon sighting in the UK agrees…" at 20:45 and 21:45 | ✅ |
| 13 | Unit outside the UK | UK result changes nothing | ✅ |
| 14 | UK unit set to local moon sighting | Silent at the Saudi result; "It has been announced that Ramadan begins on Tuesday 9 February. I repeat, …" at 21:10 | ✅ |
| 15 | Family switches to local at 21:15 after hearing "differs" | Plays again at 21:15 in the local wording | ✅ |
| 16 | Owner corrects the result at 19:05 | New message at 19:05, repeats restart from it (20:05, 21:05) | ✅ |
| 17 | "No announcement found" default | Silent; the dashboard shows "Expected" | ✅ |
| 18 | Owner taps "That's right" (same result again) | No replay | ✅ |
| 19 | Unit restarts at 19:00 | The evening's repeats carry on | ✅ |
| 20 | Arrives 23:59:50, unit restarts before it plays | Plays at 00:00, then all of Sunday | ✅ |
| 20b | Saturday 15:20 news for Monday | Saturday's plays, then Sunday 08:00–21:00 hourly, plus before Maghrib and Isha | ✅ |
| 20c | "Silence everything at night" on, news at 23:15 | 07:00 (quiet hours end), then all of Sunday | ✅ |
| 20d | UK unit switches to local before any local result | The Saudi message stops; nothing more until a local result | ✅ |
| 21 | No speaker answers twice | Retried 30 s apart, plays at 15:21; repeats follow | ✅ |
| 22 | Recordings still downloading for 7 min | Plays at 15:28 when ready; one warning in the log | ✅ |
| 23 | Recordings never arrive | Nothing plays; one warning, one CRITICAL and one Telegram alert after 30 min; no log flood | ✅ |
| 24 | Test adhan pressed at 19:19:50 | The 19:20 repeat is skipped, not talked over | ✅ |
| 25 | Eid eve, arrives while the Maghrib adhan + takbeeraat play | 18:07 (after the takbeeraat), 19:07, 19:33, 20:07, 21:07 | ✅ |
| 26 | Eid eve, arrives 15:10 | Hourly and before both adhans; 18:10 skipped (within 20 min of the Maghrib adhan) | ✅ |
| 27 | May, Isha 22:45 (after 22:00) | 17:40, 18:40, 19:40, 20:33, 21:40, 22:43 (last, before Isha) | ✅ |
| 28 | Friday: Friday content 20:05–20:35 before Maghrib | Before-Maghrib play moves to 20:03, ahead of the Friday content; 20:20 and 21:20 skipped (Friday content, evening dhikr) | ✅ |
| 29 | Summer, Isha joined to Maghrib (no Isha adhan) | Last play 21:40 (22:00 cut-off) | ✅ |

## What else was checked against the incident report

- **Lessons 27/28:** the scheduled times of pending jobs are read through the safe accessor, never through `Job.next_run_time`.
- **Lesson 37 and restarts:** every play is a scheduler job saved with its plan on disk. A restart rebuilds the jobs (scenarios 19 and 20). Nothing runs on a daemon thread.
- **B-Belgium-36:** every `add_job` uses `replace_existing`.
- **v1.9.9 / v1.16.12:**
  - 10 seconds after each play, the announcement is checked to see whether a speaker is really playing it. If none is, it is sent once more.
  - If that retry also fails, it is recorded as FAIL_VERIFIED and a Telegram alert goes out, the same as for the adhan.
  - If no speaker accepted the on-arrival play, it is retried up to 3 times.
- **Log noise:**
  - Missing recordings produce one summary line per attempt, not one line per file.
  - After a failed download, the unit waits 10 minutes before trying again.
  - An unbuildable announcement warns once and alerts once.
  - The dashboard banner stops at the first failed date lookup when the unit is offline, instead of making four slow failing calls every 30 minutes.
- **Lesson 32:** settings saves merge, so `moon_follow` survives a dashboard save.
- **Units:** ffmpeg/ffprobe are present on every unit checked (read-only), with enough free disk.

## Fixed after the independent review

- **Margin before an adhan:** raised from 20 s to 60 s, as above. The clock is read again after the audio is built.
- **A failed save of moon.json:** a write failure (full disk, read-only card) no longer leaves the unit stuck on old results. The results are used from memory.
- **"Cast from the internet" units:** the built announcement is always served from the unit itself, because it isn't on GitHub. A box that uses this setting because its speakers can't reach the unit would not hear the announcement. [VERIFY] which boxes use it.
- **Switching to local moon sighting:** if there is no local result yet, the Saudi message stops repeating (20d).
- **Silent nights:** a play that arrives during quiet hours waits until they end, instead of being dropped (20c).
- **Repeats that fire a moment late:** a before-adhan repeat that fires a few seconds late still plays.
- **Suhoor alarm:** it now holds the on-arrival play, the same way an adhan does.
- **Unexpected errors:** an unexpected error, such as a full disk, no longer loses the on-arrival play. It is retried every 2 minutes, up to 5 times.
- **News across midnight:** news that arrives or plays across midnight gets that day's plays.
- **After a restart:** the unit remembers when the last adhan began, so it doesn't talk over an adhan that was still playing when the unit restarted.
- **Files from the previous version:** a leftover pending file from v1.16.22/23 is ignored rather than logging an error at every day rebuild.
- **Turning the announcement back on:** if it is switched on again during the evening, the evening's plays return.
- **Watcher, unpublished local result:** a local result that fails to publish is decided and pushed again on the next pass, rather than waiting for a later run.
- **Watcher, Saudi errors:** an error on the Saudi side no longer stops the local watch.
- **Watcher, start time:** a new 15:07 UTC start means local watching begins on time on the second evening.

Left as they are (low risk, noted):
- Local watch needs a Saudi entry for the month. Saudi always produces one, or a default.
- A UK sighting posted after 23:50 UTC on the first evening is picked up only through the owner's Telegram answer.
- The lock is held while ffmpeg builds the audio (under a second on the Mac).
- Clock changes (BST/GMT) can shift a plan by one hour. No moon date in 2027–2030 falls on a clock-change day.

## Not covered by this simulation

- Real speakers. The proof is an unattended evening (Lessons 43/46).
- A repeat (not the on-arrival play) that no speaker accepts is not retried; the next hourly play covers it.

## Added in v1.16.27

| # | Scenario | Outcome | Result |
|---|---|---|---|
| 20e | Saudi says NOT sighted at 20:30 | "The new moon was not sighted in Saudi Arabia, therefore Ramadan will begin the day after tomorrow, on Monday 8 February. I repeat, …" at 20:30 and 21:30 | ✅ |
| 20f | Local-sighting household, Saudi NOT sighted, no local result | Silent | ✅ |
| 20g | UK unit (Saudi setting), Saudi Monday, local Tuesday | Saturday's plays and all of Sunday; nothing after midnight going into Tuesday (before this fix: an announcement at 00:05) | ✅ |
