# Moon watch — Saudi crescent announcements

Ramadan, Shawwal (Eid al-Fitr) and Dhul Hijjah start when Saudi Arabia announces
the crescent, not when a calendar says. This folder learns those announcements
automatically and every CastAdhan unit follows them.

## How it works

1. **`moonwatch.py`** runs on GitHub Actions (`.github/workflows/moonwatch.yml`),
   started at 13:17 and 15:37 UTC every day. On most days it checks the Hijri date
   and stops within seconds.
2. On the **28th, 29th and 30th of Sha'ban, Ramadan and Dhul Qa'dah** (AlAdhan's
   Saudi-adjusted calendar was out by a day on 17 May 2026, so it watches all three
   days) it polls every minute until 00:00 Makkah time. It reads:
   - posts from @HaramainInfo and @insharifain on X (only when the `X_BEARER_TOKEN`
     repo secret is set);
   - the same two accounts' public Telegram pages;
   - the Arab News, Saudi Gazette and Asharq Al-Awsat feeds, plus Google News
     results from Gulf outlets.
3. **Decision rule:**
   - One final announcement post from either account decides.
   - Without one, two different news outlets must agree.
   - Any disagreement means no decision; it keeps watching.
   - Progress updates are ignored: "not sighted *as of yet*", observatory reports,
     "scenarios", forecasts, and other countries' announcements.
   - Any dates a post names must fit the result.
4. **The decision is written to `moon.json`**: the month's start date, seen or not
   seen, and its sources. It is then committed.
5. **If a watch evening has activity but no result by 23:30 Makkah time**, it writes
   "not seen" (the month completes 30 days). The run fails so GitHub emails the repo
   owner.
6. **Units** (`app.py`, v1.16.21+):
   - They fetch `moon.json` every 10 minutes and keep a copy in `/var/lib/castadhan`.
   - For 30 days from an announced start, that date decides the Hijri date: Ramadan
     mode and suhoor, the Eid takbeeraat, and the Dhul Hijjah window. This works
     offline too.
   - Each unit sends its owner a Telegram message when a new announcement arrives.
7. On the 1st of each month the job commits a heartbeat. GitHub turns off scheduled
   workflows in repos with no activity for 60 days.

## Tested

`test_moonwatch.py` replays 12 real evenings from 2023–2026, in posting order, with
the misleading updates included. Every evening gives the right start date, and none
is decided before its result post.

Limits of this test:
- The rule was written against these same posts, so it shows the rule fits past
  wording. It can't show it will fit future wording.
- Eleven evenings use @HaramainInfo's own result posts.
- Dhul Hijjah 1447 uses news headlines only, because that evening's Haramain post
  didn't come up in search.
- The news path, run live against Google News archives, decided Eid al-Fitr and Dhul
  Hijjah 2026 correctly. For Ramadan 2026 the archive had only one item, so no
  decision.

## Announcement times found (from @HaramainInfo, UTC)

| Month | Watch evening | Result posted | Result |
|---|---|---|---|
| Ramadan 1444 | 21 Mar 2023 | 15:13 | not seen |
| Shawwal 1444 | 20 Apr 2023 | 15:26 | seen |
| Dhul Hijjah 1444 | 18 Jun 2023 | 15:48 | seen |
| Ramadan 1445 | 10 Mar 2024 | 15:08 | seen |
| Shawwal 1445 | 8 Apr 2024 | 15:12 | not seen |
| Dhul Hijjah 1445 | 6 Jun 2024 | 16:27 | seen |
| Ramadan 1446 | 28 Feb 2025 | 15:00 | seen |
| Shawwal 1446 | 29 Mar 2025 | 15:13 | seen |
| Dhul Hijjah 1446 | 27 May 2025 | 15:40 | seen |
| Ramadan 1447 | 17 Feb 2026 | 14:54 | seen |
| Shawwal 1447 | 18 Mar 2026 | 15:06 | not seen |
| Dhul Hijjah 1447 | 17 May 2026 | not found | seen (1 Dhul Hijjah = 18 May) |

## Sources considered and not used

- **AlAdhan's Saudi-adjusted calendar:** corrected after announcements, but not live.
- **Saudi Press Agency site:** its news is loaded by scripts and has no feed.
- **X without the API:** blocked.

## X API (optional, the fastest source)

- X uses pay-per-use pricing: **$0.005 per post read**
  ([pricing](https://docs.x.com/x-api/getting-started/pricing)).
- The watcher asks only for new posts since the last check.
- Estimated cost is well under $1 a year. That assumes roughly 10 posts per watch
  evening and about 7 watch evenings a year; it is an estimate, not a measurement.
- To turn it on, create an app at console.x.com, buy credit, then add its bearer
  token as the repo secret `X_BEARER_TOKEN` (Settings → Secrets and variables →
  Actions).

**Status (10 Dec 2026):**
- A developer account exists: app 33726618 under @BibiSabree79499, with $20 credit.
- The key keeps getting `401 Unauthorized` from X itself. Four keys were tested; each
  was correctly formed and sent unchanged, from GitHub and from a Mac.
- X is set aside until X's developer support explains why. Meanwhile the watcher
  runs on the free sources.
- To test a new key without saving it anywhere: `zsh moon/test_x_key.sh`.
- To test the saved key on GitHub: `gh workflow run moonwatch.yml -f selftest=true`.


## Plan B: the owner checks it on Telegram (v1.16.23)

Every result, the "no announcement found" default, and a night with no result
at all is sent to the owner on Telegram with three buttons: **That's right**,
**Seen** and **Not seen** (typing "seen" or "not seen" works too). A correction
rewrites `moon.json`; units pick it up within about 10 minutes, fix suhoor if
needed, and play the corrected announcement. The watcher listens until 12:00
UTC the next day (listen-only starts at 23:47, 03:47 and 07:47 UTC; watching
itself only ever happens 12:00–21:00 UTC). A "not found" default written on an
earlier evening stays provisional and is replaced by a real announcement. Only
messages from `TELEGRAM_CHAT_ID` count.

Setup, once: add the `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` repository
secrets, then check with `gh workflow run moonwatch.yml -f telegram_test=true`.

On the units, the announcement plays as soon as it arrives (waiting for an
adhan in progress), then again just before that evening's Maghrib and Isha
adhans.
