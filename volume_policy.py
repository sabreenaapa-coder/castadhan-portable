"""volume_policy.py — CastAdhan peripheral-audio volume + quiet-hours policy.

Built to the LOCKED v1 spec. Two independent axes, never collapsed:
  volume_category:       CORE | SECONDARY | PERIPHERAL   -> how loud (ratio of master)
  quiet_hours_behaviour: ALLOW | ATTENUATE | SUPPRESS    -> whether night can touch it
Every audio type sets BOTH. No hard-coded per-type branches in the resolver.

  ALLOW does NOT mean "loud." ALLOW means quiet hours cannot silence it; it still
  rides its volume_category at the speaker's master volume. The adhan at Fajr is
  CORE + ALLOW = master volume, uninterrupted.

THE RESOLVER is the single choke point — everything that casts audio calls
resolve_play_volume() first. It returns an int 0–100 (play at that %) or None
(do not play; log as 'suppressed', which is HEALTHY, not a failure).

LOCKED DECISIONS
  1. ATTENUATE's night floor reuses the PERIPHERAL ratio (no extra knob):
     "attenuated audio drops to the peripheral level at night."
  2. Clamp order during quiet hours: night_volume = min(category_volume,
     peripheral_volume). The night floor always wins -> "quiet but present."
  Eid: takbeeraat is PERIPHERAL+SUPPRESS (already silent in quiet hours) PLUS an
  explicit belt-and-braces rule — takbeeraat after Fajr is always suppressed.
  Quiet hours: clock-only 22:00–07:00 (explainable). quiet_strategy flag reserved
  for a v2 astro/union mode; only CLOCK_ONLY is implemented.

SILENT NIGHTS (v1.16.11, owner opt-in, OFF by default)
  quiet_hours.silence_all: true -> EVERY sound is suppressed inside quiet hours,
  the adhan included (a household that wants no sound overnight, e.g. no Fajr
  adhan before 07:30). The ONLY things that can still play are listed in
  `ramadan_exempt`, and only while it is Ramadan (default: the suhoor alarm and
  the Fajr adhan). Entries are an audio_type ("suhoor_alarm") or
  "audio_type:prayer" ("adhan:fajr"). A Ramadan-exempt sound also overrides a
  per-type SUPPRESS, so the exemption is the owner's last word. With
  silence_all off (the gift default) nothing about the locked design changes.

FAIL-SAFE: an unknown type or ANY internal error resolves to the master volume
(never None). A policy bug must never mute the adhan — worst case is "too loud."
Duration rule (owner ask): an UNMAPPED, non-adhan clip longer than 60s is treated
as PERIPHERAL (neighbour-safe). Explicitly-classified types always win, so this
never overrides the locked twilight (SECONDARY+ATTENUATE) protection.
"""
from datetime import datetime, time as _time

# Ratio of the speaker's master volume, per loudness category (Apartment profile).
_DEFAULT_RATIOS = {"CORE": 1.0, "SECONDARY": 0.4, "PERIPHERAL": 0.3}

# Per-audio-type policy, keyed by the REAL audio_type strings app.py casts with.
_DEFAULT_TYPES = {
    # CORE + ALLOW — the call to prayer + the reminders the user must hear.
    "adhan":           {"category": "CORE",      "quiet": "ALLOW"},
    "adhan_compatible":{"category": "CORE",      "quiet": "ALLOW"},
    # v1.16.19: the dua after the adhan is part of the adhan — same volume
    # (incl. the per-prayer knob), same quiet-hours / silent-nights / Ramadan rules.
    "dua_after_adhan": {"category": "CORE",      "quiet": "ALLOW"},
    "moon_announcement": {"category": "CORE",    "quiet": "ALLOW"},
    "fajr_warning":    {"category": "CORE",      "quiet": "ALLOW"},
    "dhuhr_warning":   {"category": "CORE",      "quiet": "ALLOW"},
    "asr_warning":     {"category": "CORE",      "quiet": "ALLOW"},
    "maghrib_warning": {"category": "CORE",      "quiet": "ALLOW"},
    # CORE + ALLOW — deliberate alarms that fire INSIDE quiet hours by design.
    # (Not in the abstract spec list, but the spec's own rule says Core is never
    # silenced; silencing these would defeat the alarm's entire purpose.)
    # suhoor: enabled by default, ALLOW so quiet hours can't silence the wake
    # alarm, but at a fixed 50% (per-type `ratio` override) — loud enough to wake
    # the sleeper, not the block. wakeup: CORE+ALLOW if played, but DISABLED by
    # default at the scheduler level (owner opts in via the console).
    "suhoor_alarm":    {"category": "CORE",      "quiet": "ALLOW", "ratio": 0.5},  # Ramadan ~Fajr-30m
    "wakeup":          {"category": "CORE",      "quiet": "ALLOW"},   # alarm clock (e.g. 06:30)
    # SECONDARY + ATTENUATE — the key case: the only signal Isha entered when
    # prayers are combined, so it must be quiet-but-present, never silenced.
    "twilight":        {"category": "SECONDARY", "quiet": "ATTENUATE"},
    # PERIPHERAL — the neighbour-risk audio. Eid takbeeraat is SUPPRESS (the core
    # complaint, esp. at Fajr). Owner preference (overrides the spec): dhikr + the
    # duas stay quiet-but-present at night = ATTENUATE, not silenced.
    "takbeeraat":      {"category": "PERIPHERAL", "quiet": "SUPPRESS"},
    "morning_dhikr":   {"category": "PERIPHERAL", "quiet": "ATTENUATE"},
    "evening_dhikr":   {"category": "PERIPHERAL", "quiet": "ATTENUATE"},
    "surah_kahf":      {"category": "PERIPHERAL", "quiet": "ATTENUATE"},  # Friday recitation, quiet-but-present
    "friday_prayer":   {"category": "PERIPHERAL", "quiet": "ATTENUATE"},  # Friday dua, quiet-but-present
    "dua_of_soul":     {"category": "PERIPHERAL", "quiet": "ATTENUATE"},
}

# Fail-safe for any type not in the map AND not caught by the duration rule:
# treat as CORE+ALLOW so an unmapped clip still PLAYS rather than being muted.
_DEFAULT_TYPE = {"category": "CORE", "quiet": "ALLOW"}

# Apartment profile = the gift default. Owner opts "up", never down.
DEFAULT_POLICY = {
    "enabled": True,
    "quiet_hours": {"strategy": "CLOCK_ONLY", "start": "22:00", "end": "07:00",
                    "silence_all": False},
    # Sounds that still play inside quiet hours during Ramadan (see SILENT NIGHTS).
    "ramadan_exempt": ["suhoor_alarm", "adhan:fajr"],
    "category_ratios": dict(_DEFAULT_RATIOS),
    "types": {k: dict(v) for k, v in _DEFAULT_TYPES.items()},
    "default_type": dict(_DEFAULT_TYPE),
    # v1.12 "volume mixer" — optional per-sound volume knobs (% of the speaker master).
    # adhan_volumes is keyed by prayer name (fajr/dhuhr/asr/maghrib/isha) so the same
    # adhan file can be loud at Fajr and quieter at the rest. type_volumes is keyed by
    # the audio_type string (incl. "scheduled:<id>" recitations). Both override only the
    # DAYTIME ratio; the quiet-hours axis (ATTENUATE/SUPPRESS) is unchanged, so a clip
    # set loud in the day is still neighbour-safe at night. Empty = use category ratios.
    "adhan_volumes": {},
    "type_volumes": {},
}

_DURATION_PERIPHERAL_THRESHOLD_S = 60  # non-adhan clips longer than this, if unmapped, are peripheral


def _parse_hhmm(s, fallback):
    try:
        h, m = str(s).split(":")[:2]
        return _time(int(h), int(m))
    except Exception:
        return fallback


def _pct_ratio(v):
    """A 0–100 % volume knob -> a ratio of the speaker master (0.0–1.0). A sound never
    exceeds the master, so values are clamped to [0, 100]. Returns None if unparseable
    (caller then falls back to the category ratio)."""
    try:
        return max(0, min(int(round(float(v))), 100)) / 100.0
    except Exception:
        return None


def _merge(policy):
    """Shallow-merge a caller policy over DEFAULT_POLICY so partial configs work."""
    if not policy:
        return DEFAULT_POLICY
    p = dict(DEFAULT_POLICY)
    p.update({k: v for k, v in policy.items()
              if k not in ("types", "category_ratios", "quiet_hours", "default_type")})
    p["category_ratios"] = {**_DEFAULT_RATIOS, **(policy.get("category_ratios") or {})}
    p["types"] = {**DEFAULT_POLICY["types"], **(policy.get("types") or {})}
    p["default_type"] = policy.get("default_type") or DEFAULT_POLICY["default_type"]
    p["quiet_hours"] = {**DEFAULT_POLICY["quiet_hours"], **(policy.get("quiet_hours") or {})}
    # v1.12 mixer overrides — normalise prayer keys to lowercase for robust lookup.
    p["adhan_volumes"] = {str(k).strip().lower(): v for k, v in (policy.get("adhan_volumes") or {}).items()}
    p["type_volumes"] = dict(policy.get("type_volumes") or {})
    return p


def in_quiet_hours(now, quiet_cfg):
    """Clock-only quiet-hours test, wrap-around aware (22:00–07:00 spans midnight).
    `strategy` is reserved for a v2 astro/union mode; only CLOCK_ONLY is built."""
    start = _parse_hhmm(quiet_cfg.get("start", "22:00"), _time(22, 0))
    end = _parse_hhmm(quiet_cfg.get("end", "07:00"), _time(7, 0))
    t = now.time() if isinstance(now, datetime) else now
    if start <= end:
        return start <= t < end
    return t >= start or t < end   # wraps past midnight


def _ramadan_exempt(audio_type, prayer_name, policy):
    """True if this sound is on the Ramadan exemption list. Entries match either the
    bare audio_type or "audio_type:prayer" (case-insensitive)."""
    t = str(audio_type or "").strip().lower()
    if t in ("dua_after_adhan", "moon_announcement"):
        t = "adhan"   # follows the adhan it belongs to
    pr = str(prayer_name or "").strip().lower()
    for entry in policy.get("ramadan_exempt") or []:
        e = str(entry).strip().lower()
        if e == t or (pr and e == f"{t}:{pr}"):
            return True
    return False


def _classify(audio_type, policy, duration_s):
    """Return the {category, quiet} spec for an audio type. Explicit map wins;
    otherwise the duration rule (unmapped, non-adhan, >60s -> PERIPHERAL); else
    the CORE+ALLOW fail-safe default."""
    spec = policy["types"].get(audio_type)
    if spec is not None:
        return spec
    if (audio_type != "adhan" and duration_s is not None
            and duration_s > _DURATION_PERIPHERAL_THRESHOLD_S):
        return {"category": "PERIPHERAL", "quiet": "SUPPRESS"}
    return policy["default_type"]


def default_volume_pct(audio_type):
    """Default play volume (% of master) for an audio_type under the gift profile — used
    to seed each volume-mixer knob at today's behaviour. Unmapped types (incl.
    "scheduled:<id>" recitations) default to PERIPHERAL, matching the resolver."""
    spec = _DEFAULT_TYPES.get(audio_type)
    if spec is None:
        return int(round(_DEFAULT_RATIOS["PERIPHERAL"] * 100))
    ratio = spec.get("ratio")
    if ratio is None:
        ratio = _DEFAULT_RATIOS.get(spec.get("category", "CORE"), 1.0)
    return int(round(ratio * 100))


def resolve_play_volume(audio_type, speaker_base_volume, profile_config=None,
                        now_local=None, prayer_name=None, duration_s=None,
                        ramadan=False):
    """THE choke point. Decide how a clip should play right now.

    Args:
      audio_type:          e.g. "adhan", "takbeeraat", "twilight", "suhoor_alarm".
      speaker_base_volume: the speaker's master volume as an int 0–100.
      profile_config:      optional override dict (merged over the Apartment default).
      now_local:           datetime (defaults to datetime.now()).
      prayer_name:         the prayer that triggered this clip, if any (for the
                           explicit Fajr-takbeeraat suppression).
      duration_s:          clip length in seconds, if known (for the duration rule
                           on unmapped types).
      ramadan:             True if today is Ramadan (enables `ramadan_exempt`).

    Returns int 0–100 to play at, or None to suppress (caller logs 'suppressed').
    """
    try:
        if now_local is None:
            now_local = datetime.now()
        base = max(0, min(int(round(float(speaker_base_volume))), 100))
        p = _merge(profile_config)
        # Silent nights is its own owner choice, independent of Considerate Mode:
        # turning Considerate Mode off must not quietly bring overnight sound back.
        if (p["quiet_hours"].get("silence_all") and in_quiet_hours(now_local, p["quiet_hours"])
                and not (ramadan and _ramadan_exempt(audio_type, prayer_name, p))):
            return None
        if not p.get("enabled", True):
            return base  # policy off -> behave exactly as before (master volume)

        # Eid belt-and-braces: takbeeraat after Fajr is always suppressed, even if
        # quiet hours were narrowed away from ~05:00. This is the actual complaint.
        if audio_type == "takbeeraat" and (prayer_name or "").strip().lower() == "fajr":
            return None

        spec = _classify(audio_type, p, duration_s)
        category = spec.get("category", "CORE")
        behaviour = spec.get("quiet", "ALLOW")
        ratios = p["category_ratios"]
        # Daytime volume ratio, in precedence order (the "volume mixer"):
        #   1. per-prayer adhan knob  (Fajr loud, other adhans quieter)
        #   2. explicit per-type knob (any sound file, incl. "scheduled:<id>" recitations)
        #   3. a type's pinned ratio  (e.g. suhoor at 0.5)
        #   4. the category ratio     (CORE/SECONDARY/PERIPHERAL default)
        # Only the DAYTIME level is affected; the quiet-hours behaviour below is unchanged
        # so a clip turned up in the day is still attenuated/suppressed at night.
        ratio = None
        if audio_type in ("adhan", "adhan_compatible", "dua_after_adhan", "moon_announcement") and prayer_name:
            ratio = _pct_ratio((p.get("adhan_volumes") or {}).get(str(prayer_name).strip().lower()))
        if ratio is None:
            ratio = _pct_ratio((p.get("type_volumes") or {}).get(audio_type))
        if ratio is None:
            ratio = spec.get("ratio")
        if ratio is None:
            ratio = ratios.get(category, 1.0)
        category_volume = base * ratio

        if in_quiet_hours(now_local, p["quiet_hours"]):
            # Ramadan exemption is checked first: it beats silence_all AND a
            # per-type SUPPRESS (suhoor + Fajr must wake the house in Ramadan).
            if ramadan and _ramadan_exempt(audio_type, prayer_name, p):
                return int(round(category_volume))
            if p["quiet_hours"].get("silence_all"):
                return None   # Silent nights: nothing plays, adhan included.
            if behaviour == "SUPPRESS":
                return None
            if behaviour == "ATTENUATE":
                night_floor = base * ratios.get("PERIPHERAL", 0.3)   # decision 1
                return int(round(min(category_volume, night_floor)))  # decision 2
            # ALLOW: quiet hours don't touch it.

        return int(round(category_volume))
    except Exception:
        # FAIL-SAFE: never silence audio because of a policy bug.
        try:
            return max(0, min(int(round(float(speaker_base_volume))), 100))
        except Exception:
            return 100
