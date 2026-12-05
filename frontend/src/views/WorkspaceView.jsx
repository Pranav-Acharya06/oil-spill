import React, { useState } from 'react';
import FoliumMap from '../components/FoliumMap';

export default function WorkspaceView({
  caseId,
  caseData,
  aisTracks,
  oceanCurrents,
  windData,
  spillPolygons,
  originWindow,
  hindcastData,
  forecastData,
  onNavigateToTab,
  onRunDetection,
  onRunHindcast,
  onRunAttribution,
  isDetecting,
  isHindcasting,
  isAttributing
}) {
  const [showSpill, setShowSpill] = useState(true);
  const [showCentroid, setShowCentroid] = useState(true);
  const [showHindcast, setShowHindcast] = useState(true);
  const [showAis, setShowAis] = useState(true);

  const bbox = caseData?.bbox || [18.7, 72.2, 19.3, 72.85];
  const centerLat = originWindow?.origin_centroid?.latitude || (bbox[0] + bbox[2]) / 2;
  const centerLon = originWindow?.origin_centroid?.longitude || (bbox[1] + bbox[3]) / 2;

  return (
    <div className="flex h-[calc(100vh-64px)] w-full overflow-hidden bg-background">
      {/* Center Pane: Geospatial Map Area */}
      <div className="flex-1 relative bg-surface-dim hairline-border m-2 mr-1 rounded overflow-hidden flex flex-col">
        {/* Layer Controls Float Widget */}
        <div className="absolute top-4 left-4 z-20 flex flex-col gap-2">
          <div className="bg-surface-container/95 backdrop-blur-md hairline-border p-3 rounded-sm flex flex-col gap-1.5 w-52 shadow-[0_4px_20px_rgba(0,0,0,0.5)]">
            <span className="font-mono text-[10px] text-on-surface-variant uppercase tracking-wider px-1 font-bold">
              Layer Controls
            </span>
            <label className="flex items-center gap-2 px-1.5 py-1 hover:bg-surface-variant rounded cursor-pointer font-mono text-xs text-on-surface">
              <input
                type="checkbox"
                checked={showSpill}
                onChange={(e) => setShowSpill(e.target.checked)}
                className="text-primary-container bg-surface border-outline rounded-sm"
              />
              <span>Spill Polygons</span>
            </label>
            <label className="flex items-center gap-2 px-1.5 py-1 hover:bg-surface-variant rounded cursor-pointer font-mono text-xs text-on-surface">
              <input
                type="checkbox"
                checked={showCentroid}
                onChange={(e) => setShowCentroid(e.target.checked)}
                className="text-primary-container bg-surface border-outline rounded-sm"
              />
              <span>Origin Envelope</span>
            </label>
            <label className="flex items-center gap-2 px-1.5 py-1 hover:bg-surface-variant rounded cursor-pointer font-mono text-xs text-on-surface">
              <input
                type="checkbox"
                checked={showHindcast}
                onChange={(e) => setShowHindcast(e.target.checked)}
                className="text-primary-container bg-surface border-outline rounded-sm"
              />
              <span>Drift Particles</span>
            </label>
            <label className="flex items-center gap-2 px-1.5 py-1 hover:bg-surface-variant rounded cursor-pointer font-mono text-xs text-on-surface">
              <input
                type="checkbox"
                checked={showAis}
                onChange={(e) => setShowAis(e.target.checked)}
                className="text-primary-container bg-surface border-outline rounded-sm"
              />
              <span>AIS Vessel Tracks</span>
            </label>
          </div>
        </div>

        {/* Python Folium Map (server-rendered via Python folium library) */}
        <div className="w-full h-full">
          <FoliumMap
            caseId={caseId}
            showSpill={showSpill}
            showOrigin={showCentroid}
            showParticles={showHindcast}
            showAis={showAis}
            height="100%"
          />
        </div>

        {/* Bottom Coordinates & Zoom Context Widget */}
        <div className="absolute bottom-4 left-4 z-20">
          <div className="bg-surface-container/90 backdrop-blur-md hairline-border px-4 py-2 rounded flex items-center gap-4 text-xs font-mono shadow-lg">
            <div className="flex flex-col">
              <span className="text-[10px] text-on-surface-variant uppercase">Coordinates</span>
              <span className="text-primary-container font-semibold">
                {centerLat.toFixed(4)}° N, {centerLon.toFixed(4)}° E
              </span>
            </div>
            <div className="h-6 w-px bg-outline-variant"></div>
            <div className="flex flex-col">
              <span className="text-[10px] text-on-surface-variant uppercase">Region</span>
              <span className="text-on-surface">{caseData?.region || 'Offshore Corridor'}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Right Pane: Investigation Details & Telemetry */}
      <aside className="w-[420px] bg-surface-container hairline-border m-2 ml-1 rounded overflow-y-auto flex flex-col gap-5 p-5">
        {/* Header */}
        <div className="border-b border-outline-variant pb-4 flex flex-col gap-2">
          <div className="flex justify-between items-start">
            <div>
              <h2 className="font-sans text-xl font-bold text-on-surface">Investigation Details</h2>
              <span className="font-mono text-[10px] text-primary-container uppercase tracking-widest mt-0.5 block font-bold">
                ACTIVE WORKSPACE
              </span>
            </div>
            <div className="bg-primary-container/10 border border-primary-container px-2 py-1 rounded">
              <span className="font-mono text-xs text-primary-container flex items-center gap-1 font-semibold">
                <span className="material-symbols-outlined text-sm">my_location</span>
                {caseData?.name ? caseData.name.split(' ')[0] : 'Mumbai'}
              </span>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-3 mt-2">
            <div className="p-2.5 bg-surface-dim hairline-border rounded flex flex-col gap-0.5">
              <span className="font-mono text-[10px] text-on-surface-variant uppercase">Case Reference</span>
              <span className="font-mono text-xs text-on-surface font-semibold">{caseId}</span>
            </div>
            <div className="p-2.5 bg-surface-dim hairline-border rounded flex flex-col gap-0.5">
              <span className="font-mono text-[10px] text-on-surface-variant uppercase">Incident Status</span>
              <span className="font-mono text-xs text-primary-container font-bold flex items-center gap-1">
                <span className="w-1.5 h-1.5 rounded-full bg-primary-container animate-pulse"></span>
                ACTIVE WATCH
              </span>
            </div>
          </div>
        </div>

        {/* SAR Sensor Telemetry */}
        <div className="flex flex-col gap-2 border-b border-outline-variant pb-4">
          <div className="flex items-center gap-2 text-xs font-bold text-primary-container font-mono uppercase">
            <span className="material-symbols-outlined text-base">satellite_alt</span>
            <span>Sentinel-1 SAR Scene Specifications</span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs font-mono">
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">Satellite Sensor</span>
              <span className="text-on-surface font-semibold">Sentinel-1A C-Band</span>
            </div>
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">Polarisation</span>
              <span className="text-on-surface font-semibold">VV (Co-Polarized)</span>
            </div>
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">Pixel Resolution</span>
              <span className="text-on-surface font-semibold">10.0 m / pixel</span>
            </div>
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">Acquisition Time</span>
              <span className="text-on-surface font-semibold">{caseData?.target_timestamp?.split('T')[1] || '06:00:00Z'}</span>
            </div>
          </div>
        </div>

        {/* Environmental Hydrodynamics */}
        <div className="flex flex-col gap-2 border-b border-outline-variant pb-4">
          <div className="flex items-center gap-2 text-xs font-bold text-on-surface font-mono uppercase">
            <span className="material-symbols-outlined text-base text-cyan-400">waves</span>
            <span>Environmental Conditions (HYCOM / ERA5)</span>
          </div>
          <div className="grid grid-cols-2 gap-2 text-xs font-mono">
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">Ocean Currents</span>
              <span className="text-cyan-400 font-bold">
                {oceanCurrents?.mean_speed_ms?.toFixed(2) || '0.38'} m/s
              </span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                Heading: {oceanCurrents?.dominant_direction_deg?.toFixed(0) || '065'}° ENE
              </span>
            </div>
            <div className="p-2 bg-surface-dim hairline-border rounded">
              <span className="text-[10px] text-on-surface-variant block">10m Surface Wind</span>
              <span className="text-yellow-400 font-bold">
                {windData?.mean_speed_ms?.toFixed(1) || '6.2'} m/s
              </span>
              <span className="text-[10px] text-on-surface-variant block mt-0.5">
                Heading: {windData?.dominant_direction_deg?.toFixed(0) || '245'}° WSW
              </span>
            </div>
          </div>
        </div>

        {/* Pipeline Execution Buttons */}
        <div className="flex flex-col gap-2">
          <span className="font-mono text-[10px] text-on-surface-variant uppercase tracking-wider font-bold">
            Investigation Modules
          </span>
          <div className="grid grid-cols-2 gap-2">
            <button
              onClick={() => onNavigateToTab('detection')}
              className="p-2.5 bg-surface-dim hover:bg-surface-variant border border-outline-variant text-on-surface hover:text-primary-container rounded flex items-center justify-between font-mono text-xs font-semibold transition-all cursor-pointer"
            >
              <span>1. Detection Studio</span>
              <span className="material-symbols-outlined text-sm">arrow_forward</span>
            </button>
            <button
              onClick={() => onNavigateToTab('drift')}
              className="p-2.5 bg-surface-dim hover:bg-surface-variant border border-outline-variant text-on-surface hover:text-primary-container rounded flex items-center justify-between font-mono text-xs font-semibold transition-all cursor-pointer"
            >
              <span>2. Drift Analysis</span>
              <span className="material-symbols-outlined text-sm">arrow_forward</span>
            </button>
            <button
              onClick={() => onNavigateToTab('attribution')}
              className="p-2.5 bg-surface-dim hover:bg-surface-variant border border-outline-variant text-on-surface hover:text-primary-container rounded flex items-center justify-between font-mono text-xs font-semibold transition-all cursor-pointer"
            >
              <span>3. AIS Attribution</span>
              <span className="material-symbols-outlined text-sm">arrow_forward</span>
            </button>
            <button
              onClick={() => onNavigateToTab('dossier')}
              className="p-2.5 bg-surface-dim hover:bg-surface-variant border border-outline-variant text-on-surface hover:text-primary-container rounded flex items-center justify-between font-mono text-xs font-semibold transition-all cursor-pointer"
            >
              <span>4. Legal Dossier</span>
              <span className="material-symbols-outlined text-sm">arrow_forward</span>
            </button>
          </div>
        </div>
      </aside>
    </div>
  );
}
