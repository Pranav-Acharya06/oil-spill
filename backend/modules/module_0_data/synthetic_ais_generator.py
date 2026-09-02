import math
import random
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Tuple, Optional

class SyntheticAISGenerator:
    """
    Generates realistic MarineCadastre-compliant AIS traffic with deterministic,
    verifiable anomaly profiles and seeded suspect vessels for forensic validation.
    """

    VESSEL_TYPES = [
        {"type": "Tanker - Crude Oil", "type_code": 80, "length": 274, "width": 48, "draft": 16.2},
        {"type": "Tanker - Chemical", "type_code": 82, "length": 183, "width": 32, "draft": 11.5},
        {"type": "Cargo - Container Ship", "type_code": 70, "length": 366, "width": 51, "draft": 14.8},
        {"type": "Cargo - Bulk Carrier", "type_code": 71, "length": 225, "width": 32, "draft": 12.5},
        {"type": "Fishing Vessel", "type_code": 30, "length": 45, "width": 9, "draft": 4.1},
        {"type": "Tug / Service", "type_code": 52, "length": 32, "width": 11, "draft": 3.8},
        {"type": "Passenger Ferry", "type_code": 60, "length": 120, "width": 20, "draft": 5.2}
    ]

    VESSEL_NAMES = [
        "MT Neptune Horizon", "MV Atlantic Pioneer", "Pacific Voyager",
        "Nordic Spirit", "CMA CGM Integrity", "Ever Gallant", "Maersk Bintan",
        "Stena Polaris", "Ocean Guardian", "Al-Mirqab", "Sea Explorer",
        "Silver Falcon", "Cosco Glory", "Frontier Mariner"
    ]

    def __init__(self, seed: int = 42):
        self.seed = seed
        random.seed(seed)

    def haversine_distance(self, lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        """Computes distance between two coordinates in kilometers."""
        R = 6371.0
        dlat = math.radians(lat2 - lat1)
        dlon = math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2 +
             math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) *
             math.sin(dlon / 2) ** 2)
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        return R * c

    def move_coordinate(self, lat: float, lon: float, distance_km: float, bearing_deg: float) -> Tuple[float, float]:
        """Calculates new coordinate after moving distance_km at bearing_deg."""
        R = 6371.0
        bearing_rad = math.radians(bearing_deg)
        lat_rad = math.radians(lat)
        lon_rad = math.radians(lon)

        new_lat_rad = math.asin(
            math.sin(lat_rad) * math.cos(distance_km / R) +
            math.cos(lat_rad) * math.sin(distance_km / R) * math.cos(bearing_rad)
        )
        new_lon_rad = lon_rad + math.atan2(
            math.sin(bearing_rad) * math.sin(distance_km / R) * math.cos(lat_rad),
            math.cos(distance_km / R) - math.sin(lat_rad) * math.sin(new_lat_rad)
        )
        return math.degrees(new_lat_rad), math.degrees(new_lon_rad)

    def generate_scenario(
        self,
        center_lat: float = 18.92,
        center_lon: float = 72.45,
        start_time: datetime = datetime(2026, 8, 15, 6, 0, 0),
        duration_hours: float = 12.0,
        interval_minutes: float = 10.0,
        num_normal_vessels: int = 8,
        suspect_mode: str = "full_anomaly", # 'full_anomaly', 'gap_only', 'speed_drop_only', 'none'
        spill_origin_lat: float = 18.95,
        spill_origin_lon: float = 72.48,
        spill_time: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Generates comprehensive multi-vessel AIS traffic.
        Returns flat list of AIS position records.
        """
        if spill_time is None:
            spill_time = start_time + timedelta(hours=duration_hours * 0.45)

        records: List[Dict[str, Any]] = []
        mmsi_pool = [900000000 + i * 11111 for i in range(num_normal_vessels + 2)]
        used_names = list(self.VESSEL_NAMES)
        random.shuffle(used_names)

        # 1. Generate Normal Background Vessels
        for i in range(num_normal_vessels):
            mmsi = mmsi_pool[i]
            imo = 9000000 + i * 1357
            name = used_names[i % len(used_names)]
            vtype_info = random.choice(self.VESSEL_TYPES)
            
            # Start position offset
            offset_dist = random.uniform(8.0, 35.0)
            offset_bearing = random.uniform(0, 360)
            v_lat, v_lon = self.move_coordinate(center_lat, center_lon, offset_dist, offset_bearing)
            
            # General course
            course = (offset_bearing + 180 + random.uniform(-30, 30)) % 360
            speed = random.uniform(10.0, 17.5) # knots
            
            current_time = start_time
            end_time = start_time + timedelta(hours=duration_hours)
            
            while current_time <= end_time:
                # Add slight realistic drift/heading jitter
                cog = (course + random.gauss(0, 1.5)) % 360
                sog = max(0.5, speed + random.gauss(0, 0.3))
                heading = int((cog + random.gauss(0, 1.0)) % 360)
                
                ts_str = current_time.strftime("%Y-%m-%dT%H:%M:%SZ") if current_time.tzinfo is None else current_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                records.append({
                    "mmsi": mmsi,
                    "imo": imo,
                    "vessel_name": name,
                    "vessel_type": vtype_info["type"],
                    "vessel_type_code": vtype_info["type_code"],
                    "length": vtype_info["length"],
                    "width": vtype_info["width"],
                    "draft": vtype_info["draft"],
                    "timestamp": ts_str,
                    "latitude": round(v_lat, 6),
                    "longitude": round(v_lon, 6),
                    "sog": round(sog, 2),
                    "cog": round(cog, 1),
                    "heading": heading,
                    "nav_status": "Under way using engine",
                    "is_suspect_seed": False
                })
                
                # Advance vessel position
                step_hours = interval_minutes / 60.0
                dist_step_km = (sog * 1.852) * step_hours
                v_lat, v_lon = self.move_coordinate(v_lat, v_lon, dist_step_km, cog)
                current_time += timedelta(minutes=interval_minutes)

        # 2. Generate Seeded Suspect Vessel
        if suspect_mode != "none":
            suspect_mmsi = 538009871
            suspect_imo = 9412034
            suspect_name = "MT Ocean Phantom"
            suspect_vtype = self.VESSEL_TYPES[0] # Tanker - Crude Oil
            
            # Design trajectory that crosses spill_origin at spill_time
            transit_course = 42.0 # Northeast bound
            cruising_speed = 14.8 # knots
            
            # Work backwards from spill_origin at spill_time to find start position
            time_to_spill_hours = (spill_time - start_time).total_seconds() / 3600.0
            dist_to_origin_km = (cruising_speed * 1.852) * time_to_spill_hours
            start_bearing = (transit_course + 180.0) % 360.0
            suspect_lat, suspect_lon = self.move_coordinate(spill_origin_lat, spill_origin_lon, dist_to_origin_km, start_bearing)
            
            current_time = start_time
            end_time = start_time + timedelta(hours=duration_hours)
            
            # Anomaly parameters
            gap_start = spill_time - timedelta(minutes=35)
            gap_end = spill_time + timedelta(minutes=45)
            
            while current_time <= end_time:
                # Check anomaly modes
                is_in_gap = (suspect_mode in ["full_anomaly", "gap_only"]) and (gap_start <= current_time <= gap_end)
                is_in_speed_drop = (suspect_mode in ["full_anomaly", "speed_drop_only"]) and (
                    spill_time - timedelta(minutes=40) <= current_time <= spill_time + timedelta(minutes=30)
                )
                
                # Speed profile
                if is_in_speed_drop:
                    sog = max(2.5, cruising_speed * 0.22 + random.gauss(0, 0.4)) # drastic speed drop
                    nav_status = "Engaged in illegal discharge / loitering"
                else:
                    sog = cruising_speed + random.gauss(0, 0.2)
                    nav_status = "Under way using engine"
                    
                cog = (transit_course + (random.uniform(-15, 15) if is_in_speed_drop else random.gauss(0, 0.8))) % 360
                heading = int(cog)
                
                # If NOT in deliberate AIS gap, record the transmission
                if not is_in_gap:
                    ts_str = current_time.strftime("%Y-%m-%dT%H:%M:%SZ") if current_time.tzinfo is None else current_time.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    records.append({
                        "mmsi": suspect_mmsi,
                        "imo": suspect_imo,
                        "vessel_name": suspect_name,
                        "vessel_type": suspect_vtype["type"],
                        "vessel_type_code": suspect_vtype["type_code"],
                        "length": suspect_vtype["length"],
                        "width": suspect_vtype["width"],
                        "draft": suspect_vtype["draft"],
                        "timestamp": ts_str,
                        "latitude": round(suspect_lat, 6),
                        "longitude": round(suspect_lon, 6),
                        "sog": round(sog, 2),
                        "cog": round(cog, 1),
                        "heading": heading,
                        "nav_status": nav_status,
                        "is_suspect_seed": True,
                        "seeded_anomaly_type": suspect_mode
                    })
                    
                # Advance actual vessel position regardless of AIS broadcasting
                step_hours = interval_minutes / 60.0
                dist_step_km = (sog * 1.852) * step_hours
                suspect_lat, suspect_lon = self.move_coordinate(suspect_lat, suspect_lon, dist_step_km, cog)
                current_time += timedelta(minutes=interval_minutes)

        records.sort(key=lambda x: x["timestamp"])
        return records

    def to_dataframe(self, records: List[Dict[str, Any]]) -> pd.DataFrame:
        df = pd.DataFrame(records)
        if not df.empty:
            df["timestamp"] = pd.to_datetime(df["timestamp"])
        return df

    def to_geojson_tracks(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Converts raw AIS point records into GeoJSON FeatureCollection of LineStrings with properties."""
        vessels: Dict[int, List[Dict[str, Any]]] = {}
        for r in records:
            mmsi = r["mmsi"]
            if mmsi not in vessels:
                vessels[mmsi] = []
            vessels[mmsi].append(r)
            
        features = []
        for mmsi, points in vessels.items():
            points.sort(key=lambda x: x["timestamp"])
            coordinates = [[p["longitude"], p["latitude"]] for p in points]
            meta = points[0]
            
            features.append({
                "type": "Feature",
                "geometry": {
                    "type": "LineString",
                    "coordinates": coordinates
                },
                "properties": {
                    "mmsi": mmsi,
                    "imo": meta["imo"],
                    "vessel_name": meta["vessel_name"],
                    "vessel_type": meta["vessel_type"],
                    "length": meta["length"],
                    "draft": meta["draft"],
                    "is_suspect_seed": meta.get("is_suspect_seed", False),
                    "point_count": len(points),
                    "start_time": points[0]["timestamp"],
                    "end_time": points[-1]["timestamp"],
                    "avg_sog": round(sum(p["sog"] for p in points) / len(points), 2)
                }
            })
            
        return {
            "type": "FeatureCollection",
            "features": features
        }

ais_generator = SyntheticAISGenerator()
