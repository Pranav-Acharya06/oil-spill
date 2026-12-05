/**
 * FoliumMap.jsx
 * 
 * Renders an interactive maritime map generated server-side using Python's Folium library.
 * The backend generates a full dark-themed Leaflet HTML page (via folium) and serves it at:
 *   GET /api/v1/cases/{caseId}/map/html
 * 
 * This component embeds that page via an <iframe>, giving us:
 * - Stadia Alidade Smooth Dark nautical tiles (free, no API key required)
 * - SAR spill polygon layer (GeoJSON from Python)
 * - Origin envelope circle (from hindcast origin_window.json)
 * - Lagrangian hindcast particle trails (from hindcast_trajectories.json)
 * - AIS vessel tracks with suspect highlighting (from vessel_tracks.json)
 * - Measure control, fullscreen, and layer switcher plugins
 */
import React, { useRef, useEffect, useState } from 'react';

export default function FoliumMap({
  caseId,
  showSpill = true,
  showOrigin = true,
  showParticles = true,
  showAis = true,
  selectedVesselMmsi = null,
  refreshTrigger = null,
  height = '100%',
  className = ''
}) {
  const iframeRef = useRef(null);
  const [isLoading, setIsLoading] = useState(true);
  const [hasError, setHasError] = useState(false);

  // Build the API URL with query parameters matching the layer visibility state
  const buildMapUrl = () => {
    if (!caseId) return null;
    const params = new URLSearchParams({
      show_spill: showSpill,
      show_origin: showOrigin,
      show_particles: showParticles,
      show_ais: showAis,
    });
    if (selectedVesselMmsi != null) {
      params.set('selected_mmsi', selectedVesselMmsi);
    }
    if (refreshTrigger) {
      params.set('_t', Date.now());
    }
    return `/api/v1/cases/${caseId}/map/html?${params.toString()}`;
  };

  const [mapUrl, setMapUrl] = useState(buildMapUrl());

  // Rebuild the iframe URL when relevant props change
  useEffect(() => {
    setIsLoading(true);
    setHasError(false);
    setMapUrl(buildMapUrl());
  }, [caseId, showSpill, showOrigin, showParticles, showAis, selectedVesselMmsi, refreshTrigger]);

  const handleLoad = () => {
    setIsLoading(false);
  };

  const handleError = () => {
    setIsLoading(false);
    setHasError(true);
  };

  if (!caseId) {
    return (
      <div className="w-full h-full flex items-center justify-center bg-surface-container text-on-surface-variant font-mono text-xs">
        <span>Select a case to load the map</span>
      </div>
    );
  }

  return (
    <div className={`relative w-full ${className}`} style={{ height }}>
      {/* Loading Overlay */}
      {isLoading && (
        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-surface-container-lowest gap-3">
          <div className="relative w-12 h-12">
            <span className="absolute inset-0 border-2 border-transparent border-t-primary-container rounded-full animate-spin"></span>
            <span className="absolute inset-2 border-2 border-transparent border-t-primary-container/40 rounded-full animate-spin" style={{ animationDirection: 'reverse', animationDuration: '1.5s' }}></span>
          </div>
          <div className="text-center">
            <p className="font-mono text-xs text-primary-container font-bold uppercase tracking-wider">
              Rendering Folium Maritime Map
            </p>
            <p className="font-mono text-[10px] text-on-surface-variant mt-1">
              Stadia Dark basemap • SAR Polygons • AIS Tracks
            </p>
          </div>
        </div>
      )}

      {/* Error State */}
      {hasError && (
        <div className="absolute inset-0 z-20 flex flex-col items-center justify-center bg-surface-container gap-3">
          <span className="material-symbols-outlined text-3xl text-error">error</span>
          <div className="text-center">
            <p className="font-mono text-xs text-error font-bold">Map Render Failed</p>
            <p className="font-mono text-[10px] text-on-surface-variant mt-1">
              Backend Folium service unavailable
            </p>
          </div>
          <button
            onClick={() => { setIsLoading(true); setHasError(false); setMapUrl(buildMapUrl() + '&_r=' + Date.now()); }}
            className="px-3 py-1 bg-primary-container text-[#051424] font-mono text-xs font-bold rounded hover:bg-primary cursor-pointer"
          >
            Retry
          </button>
        </div>
      )}

      {/* Python-generated Folium Map iframe */}
      {mapUrl && (
        <iframe
          ref={iframeRef}
          src={mapUrl}
          title={`OILTRACE Map — ${caseId}`}
          onLoad={handleLoad}
          onError={handleError}
          className="w-full h-full border-0 block"
          style={{
            width: '100%',
            height: '100%',
            border: 'none',
            display: 'block',
            colorScheme: 'dark',
            opacity: isLoading ? 0 : 1,
            transition: 'opacity 0.4s ease-in-out'
          }}
          allow="fullscreen"
          sandbox="allow-scripts allow-same-origin"
        />
      )}
    </div>
  );
}
