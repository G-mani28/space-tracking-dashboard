import sqlite3
import time
import requests

DB_FILE = "satellites.db"
URL = "https://api.wheretheiss.at/v1/satellites/25544"   # ISS
READINGS = 10        
DELAY = 3           

CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS satellite_speed (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    norad_id    INTEGER,
    name        TEXT,
    recorded_at TEXT,
    latitude    REAL,
    longitude   REAL,
    altitude_km REAL,
    speed_kmh   REAL,
    speed_kms   REAL
)
"""


INSERT_ROW = """
INSERT INTO satellite_speed
(norad_id, name, recorded_at, latitude, longitude, altitude_km, speed_kmh, speed_kms)
VALUES (?, ?, datetime('now'), ?, ?, ?, ?, ?)
"""

LATEST_ROWS = """
SELECT recorded_at, name,
       ROUND(latitude, 2),
       ROUND(longitude, 2),
       ROUND(altitude_km, 1),
       ROUND(speed_kmh, 2),
       ROUND(speed_kms, 3)
FROM satellite_speed
ORDER BY id DESC
LIMIT ?
"""

SUMMARY = """
SELECT name,
       COUNT(*)                  AS readings,
       ROUND(AVG(speed_kmh), 2)  AS avg_kmh,
       ROUND(MIN(speed_kmh), 2)  AS min_kmh,
       ROUND(MAX(speed_kmh), 2)  AS max_kmh,
       ROUND(AVG(speed_kms), 3)  AS avg_kms
FROM satellite_speed
GROUP BY name
"""

def main():
    conn = sqlite3.connect(DB_FILE)
    conn.execute(CREATE_TABLE)
    conn.commit()

    print("Fetching live satellite speed...\n")
    for i in range(1, READINGS + 1):
        try:
            r = requests.get(URL, timeout=10)
            r.raise_for_status()
            d = r.json()
        except Exception as e:
            print(f"Reading {i}: could not fetch data -> {e}")
            time.sleep(DELAY)
            continue

        speed_kmh = d["velocity"]
        speed_kms = speed_kmh / 3600.0

        conn.execute(INSERT_ROW, (
            d["id"], d["name"], d["latitude"], d["longitude"],
            d["altitude"], speed_kmh, speed_kms
        ))
        conn.commit()
        print(f"Reading {i}/{READINGS}: {d['name']}  "
              f"{speed_kmh:,.2f} km/h  ({speed_kms:.3f} km/s)")
        time.sleep(DELAY)

    # ---------- Output from SQL ----------
    print("\n===== Latest readings (from SQL) =====")
    print(f"{'Time (UTC)':<20}{'Name':<6}{'Lat':>8}{'Lon':>9}{'Alt km':>9}{'km/h':>12}{'km/s':>8}")
    for row in conn.execute(LATEST_ROWS, (READINGS,)):
        t, n, la, lo, al, kh, ks = row
        print(f"{t:<20}{n:<6}{la:>8}{lo:>9}{al:>9}{kh:>12,.2f}{ks:>8}")

    print("\n===== Summary (from SQL) =====")
    for row in conn.execute(SUMMARY):
        name, cnt, avg_kh, min_kh, max_kh, avg_ks = row
        print(f"Satellite : {name}")
        print(f"Readings  : {cnt}")
        print(f"Average   : {avg_kh:,} km/h  ({avg_ks} km/s)")
        print(f"Min / Max : {min_kh:,} / {max_kh:,} km/h")

    conn.close()

if __name__ == "__main__":
    main()