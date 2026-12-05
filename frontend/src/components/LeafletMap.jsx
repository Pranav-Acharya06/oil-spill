import React, { useEffect, useRef } from 'react';
import L from 'leaflet';

// Fix for default Leaflet icon paths
delete L.Icon.Default.prototype._getIconUrl;
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png',
  iconUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png',
  shadowUrl: 'https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png',
});

export default function LeafletMap({
  center = [18.9, 72.4],
  zoom = 9,
  bbox = null,
  spillPolygons = null,
  originWindow = null,
  hindcastData = null,
  forecastData = null,
  aisTracks = null,
  selectedVesselMmsi = null,
  activeTimeStep = null, // for particle animation
  height = '540px'
}) {
  const mapContainerRef = useRef(null);
  const mapInstanceRef = useRef(null);
  const layersRef = useRef({
    baseLayer: null,
    bboxLayer: null,
    spillLayer: null,
    originLayer: null,
    particlesLayer: null,
    forecastLayer: null,
    aisLayer: null,
    highlightLayer: null
  });

  // Initialize Map
  useEffect(() => {
    if (!mapContainerRef.current) return;

    if (!mapInstanceRef.current) {
      const map = L.map(mapContainerRef.current, {
        center: center,
        zoom: zoom,
        zoomControl: false,
        attributionControl: false
      });

      L.control.zoom({ position: 'topleft' }).addTo(map);

      // Stadia Alidade Smooth Dark — free dark nautical tiles, no API key required.
      // https://docs.stadiamaps.com/map-styles/alidade-smooth-dark/
      const tileLayer = L.tileLayer(
        'https://tiles.stadiamaps.com/tiles/alidade_smooth_dark/{z}/{x}/{y}{r}.png',
        {
          maxZoom: 20,
          attribution:
            '&copy; <a href="https://www.stadiamaps.com/">Stadia Maps</a> ' +
            '&copy; <a href="https://openmaptiles.org/">OpenMapTiles</a> ' +
            '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
        }
      );

      tileLayer.addTo(map);
      layersRef.current.baseLayer = tileLayer;
      mapInstanceRef.current = map;
    }

    return () => {
      if (mapInstanceRef.current) {
        mapInstanceRef.current.remove();
        mapInstanceRef.current = null;
      }
    };
  }, []);

  // Update Center / Zoom
  useEffect(() => {
    if (mapInstanceRef.current && center) {
      mapInstanceRef.current.setView(center, zoom, { animate: true });
    }
  }, [center, zoom]);

  // Render Bounding Box
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.bboxLayer) {
      map.removeLayer(layersRef.current.bboxLayer);
      layersRef.current.bboxLayer = null;
    }

    if (bbox && bbox.length === 4) {
      const [minLat, minLon, maxLat, maxLon] = bbox;
      const bounds = [[minLat, minLon], [maxLat, maxLon]];
      const rect = L.rectangle(bounds, {
        color: '#38bdf8',
        weight: 1.5,
        dashArray: '4, 4',
        fillOpacity: 0.03,
        interactive: false
      }).addTo(map);

      layersRef.current.bboxLayer = rect;
    }
  }, [bbox]);

  // Render Spill Polygons
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.spillLayer) {
      map.removeLayer(layersRef.current.spillLayer);
      layersRef.current.spillLayer = null;
    }

    if (spillPolygons && spillPolygons.features) {
      const geoLayer = L.geoJSON(spillPolygons, {
        style: (feature) => ({
          color: '#f43f5e',
          weight: 2.5,
          fillColor: '#f43f5e',
          fillOpacity: 0.45,
          className: 'spill-polygon-glow'
        }),
        onEachFeature: (feature, layer) => {
          const p = feature.properties || {};
          layer.bindPopup(`
            <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; padding: 4px;">
              <strong style="color: #e11d48; font-size: 13px;">🚨 Oil Spill Observed</strong><br/>
              <b>Area:</b> ${p.area_sqkm?.toFixed(3) || '—'} km²<br/>
              <b>Perimeter:</b> ${p.perimeter_km?.toFixed(2) || '—'} km<br/>
              <b>Elongation:</b> ${p.elongation?.toFixed(2) || '—'}<br/>
              <b>Est. Age:</b> ~${p.age_estimate?.rough_age_hours_mean?.toFixed(1) || 4.5} hrs
            </div>
          `);
        }
      }).addTo(map);

      layersRef.current.spillLayer = geoLayer;
    }
  }, [spillPolygons]);

  // Render Origin Window
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.originLayer) {
      map.removeLayer(layersRef.current.originLayer);
      layersRef.current.originLayer = null;
    }

    if (originWindow && originWindow.origin_centroid) {
      const c = originWindow.origin_centroid;
      const group = L.layerGroup().addTo(map);

      // Uncertainty Buffer Circle (meters)
      const radiusMeters = (originWindow.search_radius_km || 10.0) * 1000;
      const circle = L.circle([c.latitude, c.longitude], {
        radius: radiusMeters,
        color: '#06b6d4',
        weight: 2,
        dashArray: '6, 6',
        fillColor: '#06b6d4',
        fillOpacity: 0.12
      }).addTo(group);

      circle.bindTooltip(`Origin Uncertainty Buffer (R = ${originWindow.search_radius_km} km)`, {
        permanent: false,
        direction: 'top'
      });

      // Release Centroid Marker
      const marker = L.circleMarker([c.latitude, c.longitude], {
        radius: 8,
        color: '#ffffff',
        weight: 2,
        fillColor: '#06b6d4',
        fillOpacity: 0.95
      }).addTo(group);

      marker.bindPopup(`
        <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; padding: 4px;">
          <strong style="color: #0284c7; font-size: 13px;">🎯 Hindcast Release Origin</strong><br/>
          <b>Coordinates:</b> ${c.latitude.toFixed(4)}°N, ${c.longitude.toFixed(4)}°E<br/>
          <b>Release Window:</b><br/>
          ${originWindow.origin_time_window_start || '—'}<br/>to ${originWindow.origin_time_window_end || '—'}<br/>
          <b>Search Radius:</b> ${originWindow.search_radius_km} km
        </div>
      `);

      layersRef.current.originLayer = group;
    }
  }, [originWindow]);

  // Render Backward Hindcast Particle Trajectories
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.particlesLayer) {
      map.removeLayer(layersRef.current.particlesLayer);
      layersRef.current.particlesLayer = null;
    }

    if (hindcastData && hindcastData.particles) {
      const group = L.layerGroup().addTo(map);

      // Plot trajectory path polylines
      hindcastData.particles.slice(0, 40).forEach((p) => {
        if (!p.trajectory || p.trajectory.length < 2) return;
        const latLngs = p.trajectory.map(pt => [pt.lat, pt.lon]);
        L.polyline(latLngs, {
          color: '#38bdf8',
          weight: 1.2,
          opacity: 0.45,
          dashArray: '3, 4'
        }).addTo(group);
      });

      // If activeTimeStep is provided, plot instantaneous particles
      if (activeTimeStep !== null && hindcastData.time_steps && hindcastData.time_steps[activeTimeStep]) {
        const step = hindcastData.time_steps[activeTimeStep];
        if (step.particles) {
          step.particles.forEach((pt) => {
            L.circleMarker([pt.lat, pt.lon], {
              radius: 2.5,
              color: '#06b6d4',
              weight: 1,
              fillColor: '#22d3ee',
              fillOpacity: 0.8
            }).addTo(group);
          });
        }
      }

      layersRef.current.particlesLayer = group;
    }
  }, [hindcastData, activeTimeStep]);

  // Render Forward Forecast Trajectories
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.forecastLayer) {
      map.removeLayer(layersRef.current.forecastLayer);
      layersRef.current.forecastLayer = null;
    }

    if (forecastData && forecastData.particles) {
      const group = L.layerGroup().addTo(map);

      forecastData.particles.slice(0, 35).forEach((p) => {
        if (!p.trajectory || p.trajectory.length < 2) return;
        const latLngs = p.trajectory.map(pt => [pt.lat, pt.lon]);
        L.polyline(latLngs, {
          color: '#f59e0b',
          weight: 1.2,
          opacity: 0.5,
          dashArray: '4, 4'
        }).addTo(group);
      });

      layersRef.current.forecastLayer = group;
    }
  }, [forecastData]);

  // Render AIS Vessel Tracks & Highlight Selected Vessel
  useEffect(() => {
    const map = mapInstanceRef.current;
    if (!map) return;

    if (layersRef.current.aisLayer) {
      map.removeLayer(layersRef.current.aisLayer);
      layersRef.current.aisLayer = null;
    }

    if (aisTracks && aisTracks.features) {
      const group = L.layerGroup().addTo(map);

      aisTracks.features.forEach((feature) => {
        const p = feature.properties || {};
        const coords = feature.geometry?.coordinates || [];
        const isSelected = selectedVesselMmsi && (p.mmsi === selectedVesselMmsi || String(p.mmsi) === String(selectedVesselMmsi));
        const isSuspect = p.is_seeded_suspect || isSelected;

        if (coords.length < 2) return;

        // Convert [lon, lat] to [lat, lon]
        const latLngs = coords.map(c => [c[1], c[0]]);

        // Main trajectory line
        const polyline = L.polyline(latLngs, {
          color: isSelected ? '#f43f5e' : (isSuspect ? '#fb7185' : '#64748b'),
          weight: isSelected ? 3.5 : (isSuspect ? 2.5 : 1.5),
          opacity: isSelected ? 0.95 : (isSuspect ? 0.75 : 0.4),
          dashArray: isSelected ? null : (isSuspect ? null : '2, 3')
        }).addTo(group);

        polyline.bindPopup(`
          <div style="font-family: sans-serif; font-size: 12px; color: #0f172a; padding: 4px;">
            <strong style="color: ${isSelected ? '#e11d48' : '#0369a1'}; font-size: 13px;">🚢 ${p.vessel_name || 'Vessel'}</strong><br/>
            <b>MMSI:</b> ${p.mmsi}<br/>
            <b>Type:</b> ${p.vessel_type || 'Cargo'}<br/>
            <b>Avg Speed:</b> ${p.avg_sog_knots?.toFixed(1) || '—'} kn<br/>
            ${p.has_simulated_gap ? '<span style="color: #e11d48; font-weight: bold;">⚠️ AIS Silence / Dark Period Detected</span>' : ''}
          </div>
        `);

        // End position marker (Latest or Vessel Position)
        const lastPos = latLngs[latLngs.length - 1];
        if (lastPos) {
          const vesselMarker = L.circleMarker(lastPos, {
            radius: isSelected ? 7 : 4,
            color: isSelected ? '#ffffff' : (isSuspect ? '#f43f5e' : '#94a3b8'),
            weight: 2,
            fillColor: isSelected ? '#f43f5e' : (isSuspect ? '#fb7185' : '#334155'),
            fillOpacity: 0.9
          }).addTo(group);

          vesselMarker.bindTooltip(`${p.vessel_name || p.mmsi}`, {
            permanent: isSelected,
            direction: 'top',
            className: 'vessel-tooltip'
          });
        }
      });

      layersRef.current.aisLayer = group;
    }
  }, [aisTracks, selectedVesselMmsi]);

  return (
    <div 
      ref={mapContainerRef} 
      className="leaflet-map-wrapper"
      style={{ height: height }}
    />
  );
}
