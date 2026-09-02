import cv2
import math
import numpy as np
from typing import Dict, Any, List, Tuple, Optional

class SpillCharacterizer:
    """
    Extracts geometric polygons, morphological descriptors, physical dimensions,
    and calculates weathering / drift age heuristics from SAR segmentation masks.
    """

    def pixel_to_geo(self, px: float, py: float, height: int, width: int, bbox: List[float]) -> Tuple[float, float]:
        """
        Converts pixel coordinates (px, py) to (lat, lon) given bounding box [min_lat, min_lon, max_lat, max_lon].
        Note: py=0 is max_lat (top of image).
        """
        min_lat, min_lon, max_lat, max_lon = bbox
        lat = max_lat - (py / float(height)) * (max_lat - min_lat)
        lon = min_lon + (px / float(width)) * (max_lon - min_lon)
        return round(float(lat), 6), round(float(lon), 6)

    def characterize_spill(
        self,
        predicted_mask: np.ndarray,
        bbox: List[float],
        pixel_res_m: float = 10.0,
        min_spill_pixels: int = 40
    ) -> Dict[str, Any]:
        """
        Extracts all oil spill polygons (Class 1) and calculates morphometrics and age estimation.
        """
        height, width = predicted_mask.shape
        spill_binary = (predicted_mask == 1).astype(np.uint8)

        # Morphological opening to remove isolated single-pixel noise
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        spill_cleaned = cv2.morphologyEx(spill_binary, cv2.MORPH_OPEN, kernel)

        contours, _ = cv2.findContours(spill_cleaned, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        spill_features = []
        total_spill_area_sqkm = 0.0

        for idx, cnt in enumerate(contours):
            area_px = cv2.contourArea(cnt)
            if area_px < min_spill_pixels:
                continue

            # Polygon simplification (Douglas-Peucker algorithm)
            epsilon = 0.015 * cv2.arcLength(cnt, True)
            approx_cnt = cv2.approxPolyDP(cnt, epsilon, True)
            if len(approx_cnt) < 3:
                approx_cnt = cnt

            # Perimeter in pixels & meters
            perimeter_px = cv2.arcLength(cnt, True)
            area_sqkm = round((area_px * (pixel_res_m ** 2)) / 1e6, 4)
            perimeter_km = round((perimeter_px * pixel_res_m) / 1e3, 3)
            total_spill_area_sqkm += area_sqkm

            # Centroid
            M = cv2.moments(cnt)
            if M["m00"] > 0:
                cx_px = M["m10"] / M["m00"]
                cy_px = M["m01"] / M["m00"]
            else:
                cx_px, cy_px = approx_cnt[0][0][0], approx_cnt[0][0][1]

            centroid_lat, centroid_lon = self.pixel_to_geo(cx_px, cy_px, height, width, bbox)

            # Minimum Area Bounding Box & Orientation
            rect = cv2.minAreaRect(cnt)
            (rect_cx, rect_cy), (rect_w, rect_h), angle_deg = rect
            major_axis = max(rect_w, rect_h)
            minor_axis = max(1.0, min(rect_w, rect_h))
            elongation = round(major_axis / minor_axis, 2)
            orientation = round((angle_deg if rect_w < rect_h else angle_deg + 90) % 180, 1)

            # Compactness / Circularity (Isoperimetric quotient: 4 * pi * A / P^2)
            circularity = round((4.0 * math.pi * area_px) / (max(1.0, perimeter_px) ** 2), 3)

            # Convert contour vertices to GeoJSON polygon coordinates [lon, lat]
            geo_coords = []
            for pt in approx_cnt:
                px, py = pt[0][0], pt[0][1]
                lat, lon = self.pixel_to_geo(px, py, height, width, bbox)
                geo_coords.append([lon, lat])

            # Ensure closed polygon loop
            if geo_coords and geo_coords[0] != geo_coords[-1]:
                geo_coords.append(geo_coords[0])

            # Weathering & Age Estimate Heuristic
            age_estimate = self.estimate_spill_age(area_sqkm, perimeter_km, elongation, circularity)

            spill_features.append({
                "type": "Feature",
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [geo_coords]
                },
                "properties": {
                    "slick_id": f"SLICK-{idx+1:02d}",
                    "area_sqkm": area_sqkm,
                    "perimeter_km": perimeter_km,
                    "centroid": {"latitude": centroid_lat, "longitude": centroid_lon},
                    "elongation_ratio": elongation,
                    "elongation": elongation,
                    "orientation_deg": orientation,
                    "circularity": circularity,
                    "pixel_count": int(area_px),
                    "age_estimate": age_estimate
                }
            })

        # Sort slicks by area descending (primary slick first)
        spill_features.sort(key=lambda x: x["properties"]["area_sqkm"], reverse=True)

        primary_slick = spill_features[0]["properties"] if spill_features else None

        return {
            "total_slicks_detected": len(spill_features),
            "total_spill_area_sqkm": round(total_spill_area_sqkm, 4),
            "primary_slick": primary_slick,
            "geojson": {
                "type": "FeatureCollection",
                "features": spill_features
            }
        }

    def estimate_spill_age(
        self,
        area_sqkm: float,
        perimeter_km: float,
        elongation: float,
        circularity: float
    ) -> Dict[str, Any]:
        """
        Empirical Weathering & Age Estimation Heuristic:
        - Fresh discharge: High compactness / circularity, low edge roughness, coherent body (~ 0.5 - 2.5 hours).
        - Moderately weathered: Elongated along current/wind axis, developing feathered fingers (~ 2.5 - 6.0 hours).
        - Heavily weathered / fragmented: High perimeter-to-area ratio, low circularity, broken patches (~ 6.0 - 16.0 hours).
        """
        # Area to Perimeter ratio
        ap_ratio = area_sqkm / max(0.01, perimeter_km)

        if circularity > 0.40 and elongation < 3.0:
            stage = "Fresh Discharge"
            min_hours = 0.5
            max_hours = 2.0
            description = "Cohesive, dense slick core with minimal edge dispersion; likely released within 2 hours."
        elif elongation >= 3.0 and circularity >= 0.15:
            stage = "Partially Weathered / Elongated"
            # Scale age with elongation and ap_ratio
            min_hours = 2.0
            max_hours = 5.5
            description = "Stretched along prevailing surface currents with moderate edge feathering."
        else:
            stage = "Weathered / Dispersed Patch"
            min_hours = 5.0
            max_hours = 12.0
            description = "High perimeter fragmentation and boundary decay characteristic of multi-hour oceanic weathering."

        return {
            "weathering_stage": stage,
            "estimated_age_hours_range": [min_hours, max_hours],
            "rough_age_hours_mean": round((min_hours + max_hours) / 2.0, 1),
            "ap_ratio": round(ap_ratio, 3),
            "morphological_note": description
        }

spill_characterizer = SpillCharacterizer()
