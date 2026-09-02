import math
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, Any, List, Tuple, Optional
from backend.core.config import settings
from backend.modules.module_0_data.environmental_loader import environmental_loader

class LagrangianDriftEngine:
    """
    High-Precision 2D Lagrangian Ocean Particle Tracking Engine.
    Physics:
        dx/dt = U_current(x, t) + w_f * R(theta_w) * U_wind10(x, t) + U_diffusion
    Where:
        w_f: Windage leeway factor (~0.03 or 3% of 10m wind)
        R(theta_w): Leeway deflection angle (~0-5 degrees Coriolis)
        U_diff: Stochastic Gaussian random walk (turbulent horizontal diffusion K_h)
    """

    def __init__(
        self,
        windage_factor: float = 0.03,
        diffusion_coeff: float = 10.0, # m^2/s
        leeway_deflection_deg: float = 0.0
    ):
        self.windage_factor = windage_factor
        self.diffusion_coeff = diffusion_coeff
        self.leeway_deflection_deg = leeway_deflection_deg

    def calculate_particle_velocity(
        self,
        lat: float,
        lon: float,
        timestamp_iso: str,
        ocean_data: Dict[str, Any],
        wind_data: Dict[str, Any]
    ) -> Tuple[float, float]:
        """
        Computes total drift velocity components (u_total, v_total in m/s) at (lat, lon, t).
        """
        # 1. Hydrodynamic surface current (m/s)
        u_curr, v_curr = environmental_loader.interpolate_vectors(ocean_data, lat, lon, timestamp_iso)

        # 2. Atmospheric 10m wind leeway (m/s)
        u_wind, v_wind = environmental_loader.interpolate_vectors(wind_data, lat, lon, timestamp_iso)
        
        # Wind leeway vector
        u_leeway = u_wind * self.windage_factor
        v_leeway = v_wind * self.windage_factor

        # Leeway deflection rotation if specified
        if self.leeway_deflection_deg != 0.0:
            rad = math.radians(self.leeway_deflection_deg)
            u_rot = u_leeway * math.cos(rad) - v_leeway * math.sin(rad)
            v_rot = u_leeway * math.sin(rad) + v_leeway * math.cos(rad)
            u_leeway, v_leeway = u_rot, v_rot

        u_total = u_curr + u_leeway
        v_total = v_curr + v_leeway
        return u_total, v_total

    def step_particle(
        self,
        lat: float,
        lon: float,
        timestamp_iso: str,
        dt_seconds: float,
        ocean_data: Dict[str, Any],
        wind_data: Dict[str, Any],
        include_diffusion: bool = True
    ) -> Tuple[float, float]:
        """
        Advances a single particle by dt_seconds using Euler-Maruyama stochastic integration.
        dt_seconds can be negative (for backward hindcasting) or positive (for forward forecasting).
        """
        # Advective velocity at current position
        u_adv, v_adv = self.calculate_particle_velocity(lat, lon, timestamp_iso, ocean_data, wind_data)

        # Turbulent diffusion step: delta_x_diff = sqrt(2 * K_h * |dt|) * N(0, 1)
        u_diff, v_diff = 0.0, 0.0
        if include_diffusion and abs(dt_seconds) > 0:
            sigma_diff = math.sqrt(2.0 * self.diffusion_coeff * abs(dt_seconds))
            # Diffusion displacement in meters converted to equivalent velocity
            u_diff = (np.random.normal(0, sigma_diff) / abs(dt_seconds)) * (1.0 if dt_seconds > 0 else -1.0)
            v_diff = (np.random.normal(0, sigma_diff) / abs(dt_seconds)) * (1.0 if dt_seconds > 0 else -1.0)

        # Total displacement in meters
        dx_meters = (u_adv + u_diff) * dt_seconds
        dy_meters = (v_adv + v_diff) * dt_seconds

        # Convert meters to delta latitude and delta longitude
        # 1 deg lat ~ 111,139 meters
        # 1 deg lon ~ 111,139 * cos(lat) meters
        dlat = dy_meters / 111139.0
        cos_lat = max(0.01, math.cos(math.radians(lat)))
        dlon = dx_meters / (111139.0 * cos_lat)

        new_lat = lat + dlat
        new_lon = lon + dlon
        return round(float(new_lat), 6), round(float(new_lon), 6)

lagrangian_engine = LagrangianDriftEngine(
    windage_factor=settings.DEFAULT_WINDAGE_FACTOR,
    diffusion_coeff=settings.DEFAULT_DIFFUSION_COEFF
)
