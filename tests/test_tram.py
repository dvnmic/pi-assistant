import datetime as dt
import io
import time
import zipfile

from src.tram import gtfs
from src.tram.screen import TramScreen
from tests.helpers import cfg, render


def test_screen_asks_for_next_two_trams_of_the_configured_stop(monkeypatch):
    calls = []
    now = time.time()

    def fake_next_trams(n, frm, to):
        calls.append((n, frm, to))
        return [(now + 240, "Garcia Lorca", True), (now + 720, "Garcia Lorca", False)]

    monkeypatch.setattr(gtfs, "next_trams", fake_next_trams)
    screen = TramScreen(cfg("tram"))
    screen.update()

    assert calls == [(2, "les aubes", "corum")]
    assert len(screen.trams) == 2
    render(screen)


def test_realtime_is_used_only_when_close_to_the_schedule():
    assert gtfs.departure(1000, 1120) == (1120, True)        # 2 min late: realtime wins
    assert gtfs.departure(1000, None) == (1000, False)       # no realtime: schedule
    assert gtfs.departure(1000, 1000 + 86400) == (1000, False)  # other day's trip: ignored


def _gtfs_zip(path):
    files = {
        "stops.txt": "stop_id,stop_name\nA,Les Aubes\nC,Corum\n",
        "routes.txt": "route_id,route_type\nT4,0\n",
        "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,"
                        "start_date,end_date\nALL,1,1,1,1,1,1,1,20000101,20991231\n",
        "trips.txt": "route_id,service_id,trip_id,trip_headsign\n"
                     "T4,ALL,day,Corum\nT4,ALL,night,Corum\nT4,ALL,back,Les Aubes\n",
        "stop_times.txt": "trip_id,stop_sequence,stop_id,departure_time,arrival_time\n"
                          "day,1,A,08:00:00,\nday,2,C,08:10:00,\n"
                          "night,1,A,24:30:00,\nnight,2,C,24:40:00,\n"
                          "back,1,C,09:00:00,\nback,2,A,09:10:00,\n",
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, text in files.items():
            z.writestr(name, text)
    path.write_bytes(buf.getvalue())
    return path


def test_find_trips_keeps_one_direction_and_after_midnight_departures(tmp_path, monkeypatch):
    zip_path = _gtfs_zip(tmp_path / "GTFS.zip")
    monkeypatch.setattr(gtfs, "gtfs_path", lambda: zip_path)
    gtfs._trips_cache.clear()

    trips = gtfs.find_trips("les aubes", "corum")

    assert {tid for tid, *_ in trips} == {"day", "night"}  # "back" goes the other way
    midnight = dt.datetime.combine(dt.date.today(), dt.time()).timestamp()
    # "24:30" of yesterday's service = 00:30 today: shown right after midnight
    assert midnight + 30 * 60 in {t for _, _, t, _ in trips}
