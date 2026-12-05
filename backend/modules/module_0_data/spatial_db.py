import sqlite3
import math
from pathlib import Path
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional, Tuple
from backend.core.config import settings

class SpatialAISDatabase:
    """
    Dual-capable Spatio-Temporal Database Engine.
    Provides fast spatial/haversine queries locally with zero external dependencies,
    and provides complete PostgreSQL/PostGIS DDL and spatial GiST index schemas.
    """

    def __init__(self, db_path: Optional[Path] = None):
        self.db_path = db_path or (settings.DATA_DIR / "spatial_ais.db")
        self.init_db()

    def get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            CREATE TABLE IF NOT EXISTS vessels (
                mmsi INTEGER PRIMARY KEY,
                imo INTEGER,
                vessel_name TEXT NOT NULL,
                vessel_type TEXT NOT NULL,
                vessel_type_code INTEGER,
                length REAL,
                width REAL,
                draft REAL,
                is_suspect_seed BOOLEAN DEFAULT 0
            );
            """)

            cursor.execute("""
            CREATE TABLE IF NOT EXISTS ais_positions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                case_id TEXT NOT NULL,
                mmsi INTEGER NOT NULL,
                timestamp TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                sog REAL,
                cog REAL,
                heading INTEGER,
                nav_status TEXT,
                FOREIGN KEY (mmsi) REFERENCES vessels(mmsi)
            );
            """)

            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ais_case_time ON ais_positions(case_id, timestamp);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ais_mmsi ON ais_positions(mmsi);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_ais_coords ON ais_positions(latitude, longitude);")
            conn.commit()

    def insert_records(self, case_id: str, records: List[Dict[str, Any]]):
        with self.get_connection() as conn:
            cursor = conn.cursor()
            # Clear previous records for this case
            cursor.execute("DELETE FROM ais_positions WHERE case_id = ?", (case_id,))
            
            vessels_seen = set()
            for r in records:
                mmsi = r["mmsi"]
                if mmsi not in vessels_seen:
                    cursor.execute("""
                    INSERT OR REPLACE INTO vessels (mmsi, imo, vessel_name, vessel_type, vessel_type_code, length, width, draft, is_suspect_seed)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        mmsi,
                        r.get("imo", 0),
                        r.get("vessel_name", "UNKNOWN"),
                        r.get("vessel_type", "Cargo"),
                        r.get("vessel_type_code", 70),
                        r.get("length", 150.0),
                        r.get("width", 25.0),
                        r.get("draft", 8.0),
                        1 if r.get("is_suspect_seed", False) else 0
                    ))
                    vessels_seen.add(mmsi)

                cursor.execute("""
                INSERT INTO ais_positions (case_id, mmsi, timestamp, latitude, longitude, sog, cog, heading, nav_status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    case_id,
                    mmsi,
                    r["timestamp"],
                    r["latitude"],
                    r["longitude"],
                    r.get("sog", 0.0),
                    r.get("cog", 0.0),
                    r.get("heading", 0),
                    r.get("nav_status", "Under way")
                ))
            conn.commit()

    def query_spatiotemporal_window(
        self,
        case_id: str,
        center_lat: float,
        center_lon: float,
        radius_km: float,
        start_time_iso: str,
        end_time_iso: str
    ) -> List[Dict[str, Any]]:
        """
        Spatio-temporal candidate retrieval using bounding box pre-filter + exact Haversine distance.
        """
        # Approx bounding box for fast SQL index scan (1 deg lat ~ 111 km)
        lat_delta = (radius_km / 111.0) * 1.2
        lon_delta = (radius_km / (111.0 * max(0.1, math.cos(math.radians(center_lat))))) * 1.2

        min_lat = center_lat - lat_delta
        max_lat = center_lat + lat_delta
        min_lon = center_lon - lon_delta
        max_lon = center_lon + lon_delta

        start_norm = self._to_utc_z(start_time_iso)
        end_norm = self._to_utc_z(end_time_iso)

        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT 
                p.id, p.case_id, p.mmsi, p.timestamp, p.latitude, p.longitude, p.sog, p.cog, p.heading, p.nav_status,
                v.imo, v.vessel_name, v.vessel_type, v.vessel_type_code, v.length, v.width, v.draft, v.is_suspect_seed
            FROM ais_positions p
            JOIN vessels v ON p.mmsi = v.mmsi
            WHERE p.case_id = ?
              AND p.timestamp >= ?
              AND p.timestamp <= ?
              AND p.latitude BETWEEN ? AND ?
              AND p.longitude BETWEEN ? AND ?
            ORDER BY p.mmsi, p.timestamp ASC
            """, (case_id, start_norm, end_norm, min_lat, max_lat, min_lon, max_lon))

            rows = cursor.fetchall()

        results = []
        for row in rows:
            d = dict(row)
            # Exact Haversine check
            dist = self.haversine_distance(center_lat, center_lon, d["latitude"], d["longitude"])
            if dist <= radius_km:
                d["distance_to_center_km"] = round(dist, 3)
                results.append(d)

        return results

    def get_all_vessel_tracks(self, case_id: str) -> Dict[int, List[Dict[str, Any]]]:
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
            SELECT 
                p.*, v.imo, v.vessel_name, v.vessel_type, v.is_suspect_seed
            FROM ais_positions p
            JOIN vessels v ON p.mmsi = v.mmsi
            WHERE p.case_id = ?
            ORDER BY p.mmsi, p.timestamp ASC
            """, (case_id,))
            rows = cursor.fetchall()

        tracks: Dict[int, List[Dict[str, Any]]] = {}
        for r in rows:
            d = dict(r)
            mmsi = d["mmsi"]
            if mmsi not in tracks:
                tracks[mmsi] = []
            tracks[mmsi].append(d)
        return tracks

    @staticmethod
    def _to_utc_z(ts: str) -> str:
        clean = ts[:-1] + "+00:00" if ts.endswith("Z") else ts
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is not None:
            dt = dt.astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def get_postgis_ddl(self) -> str:
        """Returns ready-to-deploy PostgreSQL / PostGIS DDL with spatial indexing."""
        return """
-- PostgreSQL + PostGIS Schema for Enterprise Scalable AIS Spatio-Temporal Queries
CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS maritime_vessels (
    mmsi BIGINT PRIMARY KEY,
    imo BIGINT,
    vessel_name VARCHAR(128) NOT NULL,
    vessel_type VARCHAR(64) NOT NULL,
    vessel_type_code INT,
    length_meters NUMERIC(6,2),
    width_meters NUMERIC(6,2),
    draft_meters NUMERIC(5,2),
    flag_country VARCHAR(64),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ais_telemetry (
    id BIGSERIAL PRIMARY KEY,
    case_id VARCHAR(64) NOT NULL,
    mmsi BIGINT REFERENCES maritime_vessels(mmsi),
    recorded_at TIMESTAMP WITH TIME ZONE NOT NULL,
    geom GEOMETRY(Point, 4326) NOT NULL,
    sog_knots NUMERIC(5,2),
    cog_degrees NUMERIC(5,2),
    heading_degrees INT,
    nav_status VARCHAR(64)
);

-- Spatio-Temporal GiST and B-Tree Indexes
CREATE INDEX IF NOT EXISTS idx_ais_geom_gist ON ais_telemetry USING GIST(geom);
CREATE INDEX IF NOT EXISTS idx_ais_case_time ON ais_telemetry (case_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_ais_mmsi ON ais_telemetry (mmsi);

-- Example Spatio-Temporal Query:
-- SELECT v.vessel_name, t.recorded_at, ST_DistanceSphere(t.geom, ST_MakePoint(:lon, :lat)) / 1000.0 as dist_km
-- FROM ais_telemetry t
-- JOIN maritime_vessels v ON t.mmsi = v.mmsi
-- WHERE t.case_id = :case_id
--   AND t.recorded_at BETWEEN :start_time AND :end_time
--   AND ST_DWithin(t.geom::geography, ST_MakePoint(:lon, :lat)::geography, :radius_meters);
"""

spatial_db = SpatialAISDatabase()
