#!/usr/bin/env python3
"""Independent computation of the Umm al-Qura rule (from 1423 AH, per van Gent):
on the 29th, if (1) geocentric conjunction is before sunset at Makkah and
(2) the moon sets after the sun there, the next day is the 1st; otherwise the
month completes 30 days.

Astronomy: Jean Meeus, Astronomical Algorithms (2nd ed.) — ch. 49 (new moon),
ch. 47 (moon position, main periodic terms), ch. 25 (sun, low precision),
ch. 12 (sidereal time), ch. 15 (rising/setting altitudes). Standard library only.
"""
import math
from datetime import datetime, timedelta, timezone, date

D2R = math.pi / 180
MAKKAH = (21.4225, 39.8262)
DELTA_T = 69.2 / 86400          # TT - UT, days (2023-2027)


def sind(x): return math.sin(x * D2R)
def cosd(x): return math.cos(x * D2R)


def jd_from_dt(dt):
    return dt.timestamp() / 86400 + 2440587.5


def dt_from_jd(jd):
    return datetime.fromtimestamp((jd - 2440587.5) * 86400, timezone.utc)


# ---------------------------------------------------------------- ch. 49 new moon
def new_moon_jde(k):
    T = k / 1236.85
    jde = 2451550.09766 + 29.530588861 * k + 0.00015437 * T**2 - 0.000000150 * T**3 + 0.00000000073 * T**4
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    M = 2.5534 + 29.10535670 * k - 0.0000014 * T**2 - 0.00000011 * T**3
    Mp = 201.5643 + 385.81693528 * k + 0.0107582 * T**2 + 0.00001238 * T**3 - 0.000000058 * T**4
    F = 160.7108 + 390.67050284 * k - 0.0016118 * T**2 - 0.00000227 * T**3 + 0.000000011 * T**4
    Om = 124.7746 - 1.56375588 * k + 0.0020672 * T**2 + 0.00000215 * T**3
    c = (-0.40720 * sind(Mp) + 0.17241 * E * sind(M) + 0.01608 * sind(2 * Mp) + 0.01039 * sind(2 * F)
         + 0.00739 * E * sind(Mp - M) - 0.00514 * E * sind(Mp + M) + 0.00208 * E * E * sind(2 * M)
         - 0.00111 * sind(Mp - 2 * F) - 0.00057 * sind(Mp + 2 * F) + 0.00056 * E * sind(2 * Mp + M)
         - 0.00042 * sind(3 * Mp) + 0.00042 * E * sind(M + 2 * F) + 0.00038 * E * sind(M - 2 * F)
         - 0.00024 * E * sind(2 * Mp - M) - 0.00017 * sind(Om) - 0.00007 * sind(Mp + 2 * M)
         + 0.00004 * sind(2 * Mp - 2 * F) + 0.00004 * sind(3 * M) + 0.00003 * sind(Mp + M - 2 * F)
         + 0.00003 * sind(2 * Mp + 2 * F) - 0.00003 * sind(Mp + M + 2 * F) + 0.00003 * sind(Mp - M + 2 * F)
         - 0.00002 * sind(Mp - M - 2 * F) - 0.00002 * sind(3 * Mp + M) + 0.00002 * sind(4 * Mp))
    A = [299.77 + 0.107408 * k - 0.009173 * T**2, 251.88 + 0.016321 * k, 251.83 + 26.651886 * k,
         349.42 + 36.412478 * k, 84.66 + 18.206239 * k, 141.74 + 53.303771 * k, 207.14 + 2.453732 * k,
         154.84 + 7.306860 * k, 34.52 + 27.261239 * k, 207.19 + 0.121824 * k, 291.34 + 1.844379 * k,
         161.72 + 24.198154 * k, 239.56 + 25.513099 * k, 331.55 + 3.592518 * k]
    W = [0.000325, 0.000165, 0.000164, 0.000126, 0.000110, 0.000062, 0.000060, 0.000056,
         0.000047, 0.000042, 0.000040, 0.000037, 0.000035, 0.000023]
    return jde + c + sum(w * sind(a) for w, a in zip(W, A))


def conjunction_near(d: date):
    """UT datetime of the new moon nearest to date d."""
    y = d.year + (d.timetuple().tm_yday - 0.5) / 365.25
    k = round((y - 2000) * 12.3685)
    best = None
    for kk in (k - 1, k, k + 1):
        t = dt_from_jd(new_moon_jde(kk) - DELTA_T)
        if best is None or abs((t.date() - d).days) < abs((best.date() - d).days):
            best = t
    return best


# ---------------------------------------------------------------- ch. 47 moon
LR = [(0,0,1,0,6288774,-20905355),(2,0,-1,0,1274027,-3699111),(2,0,0,0,658314,-2955968),(0,0,2,0,213618,-569925),
      (0,1,0,0,-185116,48888),(0,0,0,2,-114332,-3149),(2,0,-2,0,58793,246158),(2,-1,-1,0,57066,-152138),
      (2,0,1,0,53322,-170733),(2,-1,0,0,45758,-204586),(0,1,-1,0,-40923,-129620),(1,0,0,0,-34720,108743),
      (0,1,1,0,-30383,104755),(2,0,0,-2,15327,10321),(0,0,1,2,-12528,0),(0,0,1,-2,10980,79661),
      (4,0,-1,0,10675,-34782),(0,0,3,0,10034,-23210),(4,0,-2,0,8548,-21636),(2,1,-1,0,-7888,24208),
      (2,1,0,0,-6766,30824),(1,0,-1,0,-5163,-8379),(1,1,0,0,4987,-16675),(2,-1,1,0,4036,-12831),
      (2,0,2,0,3994,-10445),(4,0,0,0,3861,-11650),(2,0,-3,0,3665,14403),(0,1,-2,0,-2689,-7003),
      (2,0,-1,2,-2602,0),(2,-1,-2,0,2390,10056),(1,0,1,0,-2348,6322),(2,-2,0,0,2236,-9884),
      (0,1,2,0,-2120,5751),(0,2,0,0,-2069,0),(2,-2,-1,0,2048,-4950),(2,0,1,-2,-1773,4130),
      (2,0,0,2,-1595,0),(4,-1,-1,0,1215,-3958),(0,0,2,2,-1110,0),(3,0,-1,0,-892,3258),
      (2,1,1,0,-810,2616),(4,-1,-2,0,759,-1897),(0,2,-1,0,-713,-2117),(2,2,-1,0,-700,2354),
      (2,1,-2,0,691,0),(2,-1,0,-2,596,0),(4,0,1,0,549,-1423),(0,0,4,0,537,-1117),
      (4,-1,0,0,520,-1571),(1,0,-2,0,-487,-1739)]
BT = [(0,0,0,1,5128122),(0,0,1,1,280602),(0,0,1,-1,277693),(2,0,0,-1,173237),(2,0,-1,1,55413),
      (2,0,-1,-1,46271),(2,0,0,1,32573),(0,0,2,1,17198),(2,0,1,-1,9266),(0,0,2,-1,8822),
      (2,-1,0,-1,8216),(2,0,-2,-1,4324),(2,0,1,1,4200),(2,1,0,-1,-3359),(2,-1,-1,1,2463),
      (2,-1,0,1,2211),(2,-1,-1,-1,2065),(0,1,-1,-1,-1870),(4,0,-1,-1,1828),(0,1,0,1,-1794),
      (0,0,0,3,-1749),(0,1,-1,1,-1565),(1,0,0,1,-1491),(0,1,1,1,-1475),(0,1,1,-1,-1410),
      (0,1,0,-1,-1344),(1,0,0,-1,-1335),(0,0,3,1,1107),(4,0,0,-1,1021),(4,0,-1,1,833)]


def moon_ecl(jde):
    T = (jde - 2451545.0) / 36525
    Lp = 218.3164477 + 481267.88123421 * T - 0.0015786 * T**2 + T**3 / 538841 - T**4 / 65194000
    D = 297.8501921 + 445267.1114034 * T - 0.0018819 * T**2 + T**3 / 545868 - T**4 / 113065000
    M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T**2 + T**3 / 24490000
    Mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T**2 + T**3 / 69699 - T**4 / 14712000
    F = 93.2720950 + 483202.0175233 * T - 0.0036539 * T**2 - T**3 / 3526000 + T**4 / 863310000
    E = 1 - 0.002516 * T - 0.0000074 * T**2
    A1, A2, A3 = 119.75 + 131.849 * T, 53.09 + 479264.290 * T, 313.45 + 481266.484 * T
    sl = sr = sb = 0.0
    for d, m, mp, f, l, r in LR:
        e = E ** abs(m)
        arg = d * D + m * M + mp * Mp + f * F
        sl += l * e * sind(arg)
        sr += r * e * cosd(arg)
    for d, m, mp, f, b in BT:
        sb += b * E ** abs(m) * sind(d * D + m * M + mp * Mp + f * F)
    sl += 3958 * sind(A1) + 1962 * sind(Lp - F) + 318 * sind(A2)
    sb += (-2235 * sind(Lp) + 382 * sind(A3) + 175 * sind(A1 - F) + 175 * sind(A1 + F)
           + 127 * sind(Lp - Mp) - 115 * sind(Lp + Mp))
    lam = Lp + sl / 1e6
    # nutation in longitude (main term) for apparent place
    Om = 125.04452 - 1934.136261 * T
    lam += (-17.20 * sind(Om) - 1.32 * sind(2 * (280.4665 + 36000.7698 * T))) / 3600
    return lam % 360, sb / 1e6, 385000.56 + sr / 1000, T


def sun_ecl(jde):
    T = (jde - 2451545.0) / 36525
    L0 = 280.46646 + 36000.76983 * T + 0.0003032 * T**2
    M = 357.52911 + 35999.05029 * T - 0.0001537 * T**2
    C = ((1.914602 - 0.004817 * T - 0.000014 * T**2) * sind(M) + (0.019993 - 0.000101 * T) * sind(2 * M)
         + 0.000289 * sind(3 * M))
    Om = 125.04 - 1934.136 * T
    return (L0 + C - 0.00569 - 0.00478 * sind(Om)) % 360, 0.0, T


def eq(lam, beta, T):
    eps = 23.4392911 - 0.0130042 * T + 0.00256 * cosd(125.04 - 1934.136 * T)
    ra = math.atan2(sind(lam) * cosd(eps) - math.tan(beta * D2R) * sind(eps), cosd(lam)) / D2R
    dec = math.asin(sind(beta) * cosd(eps) + cosd(beta) * sind(eps) * sind(lam)) / D2R
    return ra % 360, dec


def altitude(jd_ut, body):
    jde = jd_ut + DELTA_T
    if body == "sun":
        lam, beta, T = sun_ecl(jde)
    else:
        lam, beta, _, T = moon_ecl(jde)
    ra, dec = eq(lam, beta, T)
    Tu = (jd_ut - 2451545.0) / 36525
    gmst = (280.46061837 + 360.98564736629 * (jd_ut - 2451545.0) + 0.000387933 * Tu**2) % 360
    H = gmst + MAKKAH[1] - ra
    lat = MAKKAH[0]
    return math.asin(sind(lat) * sind(dec) + cosd(lat) * cosd(dec) * cosd(H)) / D2R


def moon_h0(jd_ut):
    dist = moon_ecl(jd_ut + DELTA_T)[2]
    par = math.asin(6378.14 / dist) / D2R
    return 0.7275 * par - 0.5667


def setting_time(day: date, body, lo_h=12.0, hi_h=19.0):
    """UT of setting at Makkah on civil date `day` (search window in UT hours)."""
    base = jd_from_dt(datetime(day.year, day.month, day.day, tzinfo=timezone.utc))
    f = (lambda jd: altitude(jd, "sun") + 0.8333) if body == "sun" else (lambda jd: altitude(jd, "moon") - moon_h0(jd))
    a, b = base + lo_h / 24, base + hi_h / 24
    if f(a) < 0 or f(b) > 0:
        return None
    for _ in range(50):
        m = (a + b) / 2
        if f(m) > 0:
            a = m
        else:
            b = m
    return dt_from_jd((a + b) / 2)


def evening(day: date, conj: datetime):
    ss = setting_time(day, "sun")
    ms = setting_time(day, "moon", 8.0, 23.0)
    return ss, ms, conj < ss, (ms is not None and ms > ss)


def predicted_first_day(conj: datetime):
    """The Umm al-Qura rule: the first evening (at or after the conjunction day)
    meeting both conditions is taken as the 29th; the 1st is the next day."""
    d = conj.date()
    for k in range(0, 3):
        day = d + timedelta(days=k)
        ss, ms, c1, c2 = evening(day, conj)
        if c1 and c2:
            return day + timedelta(days=1), (day, ss, ms, c1, c2)
    return None, None


if __name__ == "__main__":
    import json, subprocess, sys
    ANN = [("Ramadan 1444", "2023-03-23"), ("Shawwal 1444", "2023-04-21"), ("Dhul Hijjah 1444", "2023-06-19"),
           ("Ramadan 1445", "2024-03-11"), ("Shawwal 1445", "2024-04-10"), ("Dhul Hijjah 1445", "2024-06-07"),
           ("Ramadan 1446", "2025-03-01"), ("Shawwal 1446", "2025-03-30"), ("Dhul Hijjah 1446", "2025-05-28"),
           ("Ramadan 1447", "2026-02-18"), ("Shawwal 1447", "2026-03-20"), ("Dhul Hijjah 1447", "2026-05-18")]
    print("Check against moonsighting.com: conjunction of Ramadan 1448 =",
          conjunction_near(date(2027, 2, 6)).strftime("%d %b %Y %H:%M UT"), "(site says 6 Feb 2027 15:56 UT)\n")
    print(f"{'Month':17s} {'Saudi 1st':10s} {'Rule 1st':10s}  conjunction(UT)   29th-evening sunset/moonset UT (lag)")
    hits = 0
    for name, d in ANN + [("Ramadan 1448", None)]:
        approx = date.fromisoformat(d) - timedelta(days=1) if d else date(2027, 2, 6)
        conj = conjunction_near(approx)
        first, info = predicted_first_day(conj)
        day, ss, ms, c1, c2 = info
        # also show the conjunction-day evening when it failed
        cd = conj.date()
        ss0, ms0, c10, c20 = evening(cd, conj)
        why = "" if (c10 and c20) else f"  [{cd:%d %b}: {'conj after sunset' if not c10 else 'moon set before sun'}]"
        lag = (ms - ss).total_seconds() / 60
        ok = d and first.isoformat() == d
        hits += bool(ok)
        print(f"{name:17s} {d or '   ?    ':10s} {first.isoformat():10s}  {conj:%d %b %H:%M}      "
              f"{day:%d %b} {ss:%H:%M}/{ms:%H:%M} (+{lag:.0f} min){why}  {'MATCH' if ok else ('' if not d else 'DIFFERS')}")
    print(f"\nIndependent rule matched Saudi's announced 1st day in {hits} of {len(ANN)}")
