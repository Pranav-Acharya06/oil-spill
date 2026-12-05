import React, { useState, useEffect } from 'react';
import FoliumMap from '../components/FoliumMap';

export default function DriftView({
  caseId,
  caseData,
  originWindow,
  hindcastData,
  forecastData,
  spillPolygons,
  onRunHindcast,
  onRunForecast,
  isHindcasting,
  isForecasting
}) {
  const [hindcastHours, setHindcastHours] = useState(5.0);
  const [forecastHours, setForecastHours] = useState(18.0);
  const [numParticles, setNumParticles] = useState(80);
  const [timeStepMinutes, setTimeStepMinutes] = useState(10.0);

  // Time Slider Player State
  const [isPlaying, setIsPlaying] = useState(false);
  const [activeStepIndex, setActiveStepIndex] = useState(0);

  const bbox = caseData?.bbox || [18.7, 72.2, 19.3, 72.85];
  const centerLat = originWindow?.origin_centroid?.latitude || (bbox[0] + bbox[2]) / 2;
  const centerLon = originWindow?.origin_centroid?.longitude || (bbox[1] + bbox[3]) / 2;

  const timeSteps = hindcastData?.timeline || [];
  const maxSteps = timeSteps.length > 0 ? timeSteps.length - 1 : 0;

  // Auto-play timer
  useEffect(() => {
    let interval = null;
    if (isPlaying && maxSteps > 0) {
      interval = setInterval(() => {
        setActiveStepIndex((prev) => {
          if (prev >= maxSteps) {
            setIsPlaying(false);
            return maxSteps;
          }
          return prev + 1;
        });
      }, 500);
    }
    return () => clearInterval(interval);
  }, [isPlaying, maxSteps]);

  const currentStep = timeSteps[activeStepIndex] || null;

  return (
    <div className="flex h-[calc(100vh-64px)] w-full overflow-hidden bg-background">
      {/* Center Pane: Interactive Map & Time Player */}
      <section className="flex-1 bg-surface-container hairline-border m-2 mr-1 rounded overflow-hidden flex flex-col relative">
        <div className="w-full h-full">
          <FoliumMap
            caseId={caseId}
            showSpill={true}
            showOrigin={true}
            showParticles={true}
            showAis={false}
            refreshTrigger={hindcastData || forecastData || originWindow}
            height="100%"
          />
        </div>

        {/* Floating Time Slider Player */}
        {timeSteps.length > 0 && (
          <div className="absolute bottom-4 left-4 right-4 z-20 bg-surface-container/95 backdrop-blur-md hairline-border p-3.5 rounded flex items-center gap-4 text-xs font-mono shadow-[0_4px_25px_rgba(0,0,0,0.6)]">
            <button
              onClick={() => setIsPlaying(!isPlaying)}
              className="w-8 h-8 rounded bg-primary-container text-[#051424] flex items-center justify-center hover:bg-primary transition-colors cursor-pointer"
            >
              <span className="material-symbols-outlined text-base">
                {isPlaying ? 'pause' : 'play_arrow'}
              </span>
            </button>

            <div className="flex-1 flex flex-col gap-1">
              <div className="flex justify-between text-[11px]">
                <span className="text-on-surface-variant">t₀ (Observation)</span>
                <span className="text-primary-container font-bold">
                  {currentStep
                    ? `-${(currentStep.hours_before_sar ?? 0).toFixed(1)}h | ${currentStep.timestamp}`
                    : '0.0h'}
                </span>
                <span className="text-on-surface-variant">t_origin (Release Origin)</span>
              </div>
              <input
                type="range"
                min="0"
                max={maxSteps}
                value={activeStepIndex}
                onChange={(e) => {
                  setIsPlaying(false);
                  setActiveStepIndex(parseInt(e.target.value));
                }}
                className="w-full accent-[#00e5ff] cursor-pointer"
              />
            </div>
          </div>
        )}

        {/* Legend */}
        <div className="absolute top-4 left-4 z-20 bg-surface-container/90 backdrop-blur-md hairline-border p-3 rounded flex flex-col gap-1.5 text-xs font-mono">
          <span className="text-[10px] text-on-surface-variant uppercase font-bold">Drift Model Layers</span>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-error"></span>
            <span className="text-on-surface">Observed Slick</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-[#00e5ff]"></span>
            <span className="text-primary-container">Backward Hindcast Path</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-yellow-400"></span>
            <span className="text-yellow-400">Forward Forecast Plume</span>
          </div>
        </div>
      </section>

      {/* Right Pane: Lagrangian Telemetry & Controls */}
      <aside className="w-[420px] bg-surface-container hairline-border m-2 ml-1 rounded overflow-y-auto flex flex-col gap-5 p-5">
        <div>
          <h2 className="font-sans text-xl font-bold text-on-surface">Drift Modeling</h2>
          <span className="font-mono text-[10px] text-primary-container uppercase tracking-widest mt-0.5 block font-bold">
            MODULE B — HYDRODYNAMIC TRAJECTORIES
          </span>
        </div>

        {/* Origin Window Card */}
        <div className="flex flex-col gap-3 p-4 bg-surface-dim hairline-border rounded">
          <span className="font-mono text-[11px] text-primary-container uppercase tracking-wider font-bold flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">my_location</span>
            Reconstructed Space-Time Origin
          </span>

          {originWindow ? (
            <div className="flex flex-col gap-2.5 font-mono text-xs">
              <div className="p-3 bg-surface-container hairline-border rounded">
                <span className="text-[10px] text-on-surface-variant block">Release Origin Centroid</span>
                <span className="font-bold text-primary-container text-sm">
                  {originWindow.origin_centroid?.latitude.toFixed(4)}° N, {originWindow.origin_centroid?.longitude.toFixed(4)}° E
                </span>
                <span className="text-[10px] text-on-surface-variant block mt-0.5">
                  Search Radius: <b>{originWindow.search_radius_km || 15} km</b>
                </span>
              </div>

              <div className="p-2.5 bg-surface-container hairline-border rounded flex flex-col gap-1 text-[11px]">
                <span className="text-[10px] text-on-surface-variant uppercase font-bold">Temporal Release Window:</span>
                <div>Start: <b className="text-on-surface">{originWindow.origin_time_window_start}</b></div>
                <div>Peak: <b className="text-primary-container">{originWindow.estimated_origin_time}</b></div>
                <div>End: &nbsp;<b className="text-on-surface">{originWindow.origin_time_window_end}</b></div>
              </div>

              {/* ── Ensemble Statistics (real computed values, no fallbacks) ── */}
              <div className="flex flex-col gap-2 text-[11px]">
                <div className="grid grid-cols-2 gap-2">
                  <div className="p-2 bg-surface-container hairline-border rounded">
                    <span className="text-[10px] text-on-surface-variant block">Net Hindcast Displacement</span>
                    <span className="font-bold text-on-surface">
                      {originWindow.drift_distance_km != null
                        ? `${originWindow.drift_distance_km.toFixed(1)} km`
                        : <span className="text-on-surface-variant">N/A</span>}
                    </span>
                  </div>
                  <div className="p-2 bg-surface-container hairline-border rounded">
                    <span className="text-[10px] text-on-surface-variant block">Particle Convergence</span>
                    <span className="font-bold text-green-400">
                      {originWindow.particle_convergence_pct != null
                        ? `${originWindow.particle_convergence_pct.toFixed(1)}%`
                        : <span className="text-on-surface-variant font-normal">N/A</span>}
                    </span>
                  </div>
                </div>
                <div className="p-2 bg-surface-container hairline-border rounded">
                  <span className="text-[10px] text-on-surface-variant block">Origin Uncertainty Radius</span>
                  <span className="font-bold text-yellow-400">
                    {originWindow.particle_spread_km != null
                      ? `${originWindow.particle_spread_km.toFixed(2)} km`
                      : <span className="text-on-surface-variant font-normal">N/A</span>}
                  </span>
                  <span className="text-[10px] text-on-surface-variant block mt-0.5">
                    1-σ ensemble spread at origin time
                  </span>
                </div>
              </div>
            </div>
          ) : (
            <p className="text-on-surface-variant font-mono text-xs text-center py-4">
              Run Backward Hindcast below to reconstruct the origin window.
            </p>
          )}
        </div>

        {/* Simulation Physics Controls */}
        <div className="flex flex-col gap-3 p-4 bg-surface-dim hairline-border rounded font-mono text-xs">
          <span className="text-[11px] text-primary-container uppercase tracking-wider font-bold flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">tune</span>
            Lagrangian Simulation Controls
          </span>

          <div className="flex flex-col gap-1">
            <div className="flex justify-between text-[11px]">
              <span className="text-on-surface-variant">Backward Hindcast Duration</span>
              <span className="text-primary-container font-bold">{hindcastHours} Hours</span>
            </div>
            <input
              type="range"
              min="1"
              max="12"
              step="0.5"
              value={hindcastHours}
              onChange={(e) => setHindcastHours(parseFloat(e.target.value))}
              className="accent-[#00e5ff] cursor-pointer"
            />
          </div>

          <div className="flex flex-col gap-1">
            <div className="flex justify-between text-[11px]">
              <span className="text-on-surface-variant">Forward Forecast Duration</span>
              <span className="text-yellow-400 font-bold">{forecastHours} Hours</span>
            </div>
            <input
              type="range"
              min="6"
              max="48"
              step="2"
              value={forecastHours}
              onChange={(e) => setForecastHours(parseFloat(e.target.value))}
              className="accent-[#00e5ff] cursor-pointer"
            />
          </div>

          <div className="flex flex-col gap-1">
            <div className="flex justify-between text-[11px]">
              <span className="text-on-surface-variant">Simulation Particles (N)</span>
              <span className="text-on-surface font-bold">{numParticles}</span>
            </div>
            <input
              type="range"
              min="20"
              max="160"
              step="20"
              value={numParticles}
              onChange={(e) => setNumParticles(parseInt(e.target.value))}
              className="accent-[#00e5ff] cursor-pointer"
            />
          </div>

          <div className="grid grid-cols-2 gap-2 mt-2">
            <button
              onClick={() => onRunHindcast({ hindcast_hours: Number(hindcastHours), num_particles: Number(numParticles), time_step_minutes: Number(timeStepMinutes) })}
              disabled={isHindcasting}
              className="py-2 px-3 bg-primary-container text-[#051424] font-sans text-xs font-bold rounded flex items-center justify-center gap-1 hover:bg-primary transition-all disabled:opacity-50 cursor-pointer"
            >
              <span className="material-symbols-outlined text-sm">history</span>
              <span>{isHindcasting ? 'Running...' : 'Hindcast (-Δt)'}</span>
            </button>

            <button
              onClick={() => onRunForecast({ forecast_hours: Number(forecastHours), num_particles: Number(numParticles), time_step_minutes: 20.0 })}
              disabled={isForecasting}
              className="py-2 px-3 bg-surface-container hover:bg-surface-variant border border-outline-variant text-yellow-400 font-sans text-xs font-bold rounded flex items-center justify-center gap-1 transition-all disabled:opacity-50 cursor-pointer"
            >
              <span className="material-symbols-outlined text-sm">fast_forward</span>
              <span>{isForecasting ? 'Running...' : 'Forecast (+Δt)'}</span>
            </button>
          </div>
        </div>
      </aside>
    </div>
  );
}
