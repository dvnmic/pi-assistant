#!/usr/bin/env python3
"""Next trams for TaM Montpellier (static GTFS + realtime feed).

    python3 -m src.tram.gtfs                    # Les Aubes -> Corum
    python3 -m src.tram.gtfs pompignan corum    # any other stop
"""
import csv, io, sys, time, zipfile, pathlib, datetime as dt
import requests
from google.transit import gtfs_realtime_pb2

BASE = "https://gtfsproxy.e-tam.fr/COMMON/"
CACHE = pathlib.Path.home() / ".cache" / "tam"; CACHE.mkdir(parents=True, exist_ok=True)
FROM, TO = "les aubes", "corum"
_trips_cache = {}  # (from, to, date, zip mtime) -> trips of the day


def fetch(name):
    r = requests.get(BASE + name, timeout=30)
    if not r.ok:
        raise RuntimeError(f"{name}: HTTP {r.status_code}")
    return r.content


def gtfs_path():
    f = CACHE / "GTFS.zip"
    if not f.exists() or time.time() - f.stat().st_mtime > 12 * 3600:
        f.write_bytes(fetch("GTFS.zip"))
    return f


def rows(z, name):
    if name not in z.namelist(): return []
    return csv.DictReader(io.TextIOWrapper(z.open(name), encoding="utf-8-sig"))


def secs(t):
    h, m, s = map(int, t.split(":")); return h * 3600 + m * 60 + s


def active_services(z, today):
    ds, wd = today.strftime("%Y%m%d"), today.strftime("%A").lower()
    ok = set()
    for r in rows(z, "calendar.txt"):
        if r["start_date"] <= ds <= r["end_date"] and r[wd] == "1": ok.add(r["service_id"])
    for r in rows(z, "calendar_dates.txt"):
        if r["date"] == ds:
            (ok.add if r["exception_type"] == "1" else ok.discard)(r["service_id"])
    return ok


def find_trips(frm=FROM, to=TO):
    """Today's trips going through `frm` then `to` (short direction only).
    The result is cached in memory: stop_times.txt is heavy to parse on a Pi."""
    path = gtfs_path(); today = dt.date.today()
    key = (frm.lower(), to.lower(), today, path.stat().st_mtime)
    if key in _trips_cache:
        return _trips_cache[key]
    frm, to = frm.lower(), to.lower()
    z = zipfile.ZipFile(path)
    stops = {r["stop_id"]: r["stop_name"].lower() for r in rows(z, "stops.txt")}
    a_ids = {i for i, n in stops.items() if frm in n}
    c_ids = {i for i, n in stops.items() if n.strip() == to or n.startswith(to + " ")}
    tram = {r["route_id"] for r in rows(z, "routes.txt") if r["route_type"] == "0"}
    svc = active_services(z, today)
    trips = {r["trip_id"]: r for r in rows(z, "trips.txt")
             if r["route_id"] in tram and r["service_id"] in svc}
    seq = {}
    for r in rows(z, "stop_times.txt"):
        if r["trip_id"] in trips:
            seq.setdefault(r["trip_id"], []).append(
                (int(r["stop_sequence"]), r["stop_id"], r["departure_time"] or r["arrival_time"]))
    found = []
    for tid, lst in seq.items():
        lst.sort()
        a = next((i for i, s in enumerate(lst) if s[1] in a_ids), None)
        c = next((i for i, s in enumerate(lst) if s[1] in c_ids and a is not None and i > a), None)
        if a is not None and c is not None:
            found.append((c - a, tid, lst[a][1], lst[a][2], trips[tid]))
    res = []
    if found:
        best = min(f[0] for f in found)          # keep only the short direction
        midnight = dt.datetime.combine(today, dt.time()).timestamp()
        res = [(tid, sid, midnight + secs(t), tr) for gap, tid, sid, t, tr in found if gap == best]
    _trips_cache.clear()
    _trips_cache[key] = res
    return res


def realtime():
    feed = gtfs_realtime_pb2.FeedMessage()
    feed.ParseFromString(fetch("TripUpdate.pb"))
    out = {}
    for e in feed.entity:
        if e.HasField("trip_update"):
            tu = e.trip_update
            for u in tu.stop_time_update:
                t = u.departure.time or u.arrival.time
                if t: out[(tu.trip.trip_id, u.stop_id)] = t
    return out


def next_trams(n=3, frm=FROM, to=TO):
    rt, now, res = realtime(), time.time(), []
    for tid, sid, sched, tr in find_trips(frm, to):
        t = rt.get((tid, sid), sched)
        if t >= now - 30:
            res.append((t, tr.get("trip_headsign", ""), (tid, sid) in rt))
    return sorted(res)[:n]


if __name__ == "__main__":
    frm, to = (sys.argv[1], sys.argv[2]) if len(sys.argv) >= 3 else (FROM, TO)
    now = time.time()
    for t, head, live in next_trams(3, frm, to) or []:
        m = max(0, round((t - now) / 60))
        print(f"{time.strftime('%H:%M', time.localtime(t))}  {'now' if m == 0 else f'{m} min'}"
              f"{'' if live else ' (sched.)'}  {head}")
