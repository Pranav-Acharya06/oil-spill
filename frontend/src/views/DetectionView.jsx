import React, { useState } from 'react';
import FoliumMap from '../components/FoliumMap';

export default function DetectionView({
  caseId,
  caseData,
  detectionData,
  onRunDetection,
  isDetecting,
  spillPolygons,
  sarMetadata
}) {
  const [modelId, setModelId] = useState('unet_sar_v1');
  const [filterType, setFilterType] = useState('lee');
  const [filterWindow, setFilterWindow] = useState(5);
  const [confThreshold, setConfThreshold] = useState(0.50);
  const [activeLayer, setActiveLayer] = useState('overlay'); // 'original', 'mask', 'overlay', 'map'
  const [maskOpacity, setMaskOpacity] = useState(0.65);

  const bbox = caseData?.bbox || [18.7, 72.2, 19.3, 72.85];
  const centerLat = (bbox[0] + bbox[2]) / 2;
  const centerLon = (bbox[1] + bbox[3]) / 2;

  const summary = detectionData?.summary || {};
  const primarySlick = summary?.primary_slick;
  const ageEstimate = primarySlick?.age_estimate;

  const handleRun = () => {
    onRunDetection({
      model_id: modelId,
      filter_type: filterType,
      filter_window: Number(filterWindow),
      confidence_threshold: Number(confThreshold)
    });
  };

  return (
    <div className="flex h-[calc(100vh-64px)] w-full overflow-hidden bg-background">
      {/* Left Pane: SAR Radar Image Viewer */}
      <section className="flex-1 bg-surface-container hairline-border m-2 mr-1 rounded overflow-hidden flex flex-col relative">
        {/* Viewer Toolbar */}
        <div className="h-12 border-b border-outline-variant bg-surface-container-lowest flex items-center justify-between px-4 shrink-0 z-10">
          <div className="flex items-center gap-2 font-mono text-xs">
            <span className="material-symbols-outlined text-primary-container text-base">satellite_alt</span>
            <span className="font-semibold text-on-surface">Sentinel-1 SAR C-Band</span>
            <span className="text-on-surface-variant ml-2">ACQ: {caseData?.target_timestamp || '2026-08-15T11:30:00Z'}</span>
          </div>

          {/* Layer Controls */}
          <div className="flex bg-surface-container-highest rounded border border-outline-variant overflow-hidden font-mono text-xs">
            <button
              onClick={() => setActiveLayer('original')}
              className={`px-3 py-1 transition-colors cursor-pointer ${
                activeLayer === 'original' ? 'bg-primary-container text-[#051424] font-bold' : 'text-on-surface-variant hover:bg-surface-variant'
              }`}
            >
              Original
            </button>
            <button
              onClick={() => setActiveLayer('mask')}
              className={`px-3 py-1 border-l border-outline-variant transition-colors cursor-pointer ${
                activeLayer === 'mask' ? 'bg-primary-container text-[#051424] font-bold' : 'text-on-surface-variant hover:bg-surface-variant'
              }`}
            >
              Mask
            </button>
            <button
              onClick={() => setActiveLayer('overlay')}
              className={`px-3 py-1 border-l border-outline-variant transition-colors cursor-pointer ${
                activeLayer === 'overlay' ? 'bg-primary-container text-[#051424] font-bold' : 'text-on-surface-variant hover:bg-surface-variant'
              }`}
            >
              Overlay
            </button>
            <button
              onClick={() => setActiveLayer('map')}
              className={`px-3 py-1 border-l border-outline-variant transition-colors cursor-pointer ${
                activeLayer === 'map' ? 'bg-primary-container text-[#051424] font-bold' : 'text-on-surface-variant hover:bg-surface-variant'
              }`}
            >
              GeoJSON Map
            </button>
          </div>
        </div>

        {/* Canvas Area */}
        <div className="flex-1 relative bg-surface-container-lowest w-full h-full overflow-hidden flex items-center justify-center">
          {activeLayer === 'map' ? (
            <FoliumMap
              caseId={caseId}
              showSpill={true}
              showOrigin={false}
              showParticles={false}
              showAis={false}
              height="100%"
            />
          ) : (
            <div className="relative w-full h-full flex items-center justify-center p-4">
              {/* Raw SAR preview image */}
              {(activeLayer === 'original' || activeLayer === 'overlay') && (
                <img
                  src={`/api/v1/cases/${caseId}/sar/preview`}
                  alt="Raw SAR Scene"
                  className="max-w-full max-h-full object-contain rounded filter contrast-125 brightness-95"
                />
              )}

              {/* Segmented mask layer */}
              {(activeLayer === 'mask' || activeLayer === 'overlay') && (
                <img
                  src={`/api/v1/detection/${caseId}/mask-image?t=${detectionData?.summary?.total_spill_area_sqkm ?? ''}-${detectionData?.summary?.model_used?.model_id ?? ''}-${detectionData?.summary?.filter_applied ?? ''}`}
                  alt="AI Segmentation Mask"
                  onError={(e) => { e.target.style.display = 'none'; }}
                  style={{ opacity: activeLayer === 'overlay' ? maskOpacity : 1.0 }}
                  className={`${activeLayer === 'overlay' ? 'absolute' : ''} max-w-full max-h-full object-contain pointer-events-none`}
                />
              )}

              {!detectionData && activeLayer !== 'original' && (
                <div className="absolute inset-0 flex flex-col items-center justify-center text-on-surface-variant font-mono text-xs gap-2 pointer-events-none">
                  <span className="material-symbols-outlined text-3xl opacity-40">radar</span>
                  <span>Click "Execute Detection & Characterization" to run neural segmentation</span>
                </div>
              )}
            </div>
          )}

          {/* Opacity slider for overlay mode */}
          {activeLayer === 'overlay' && (
            <div className="absolute bottom-4 left-4 z-20 bg-surface-container/90 backdrop-blur-md hairline-border px-3 py-2 rounded flex items-center gap-3 text-xs font-mono">
              <span className="text-on-surface-variant text-[11px] uppercase">Mask Opacity:</span>
              <input
                type="range"
                min="0.1"
                max="1.0"
                step="0.05"
                value={maskOpacity}
                onChange={(e) => setMaskOpacity(parseFloat(e.target.value))}
                className="w-28 accent-[#00e5ff] cursor-pointer"
              />
              <span className="text-primary-container font-bold">{(maskOpacity * 100).toFixed(0)}%</span>
            </div>
          )}
        </div>

        {/* Multi-Class Color Legend Footer */}
        <div className="h-10 border-t border-outline-variant bg-surface-container-lowest flex items-center justify-center gap-6 px-4 shrink-0 font-mono text-[11px]">
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#0f2043]"></span>
            <span className="text-on-surface-variant">Sea (0)</span>
          </span>
          <span className="flex items-center gap-1.5 font-bold text-error">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#eb2d2d] shadow-[0_0_6px_rgba(235,45,45,0.6)]"></span>
            <span>Oil Slick (1)</span>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#8e44ad]"></span>
            <span className="text-on-surface-variant">Lookalike (2)</span>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#f1c40f]"></span>
            <span className="text-on-surface-variant">Ship (3)</span>
          </span>
          <span className="flex items-center gap-1.5">
            <span className="w-2.5 h-2.5 rounded-sm bg-[#d3a86b]"></span>
            <span className="text-on-surface-variant">Land (4)</span>
          </span>
        </div>
      </section>

      {/* Right Pane: Detection Parameters & Spill Characterization */}
      <aside className="w-[420px] bg-surface-container hairline-border m-2 ml-1 rounded overflow-y-auto flex flex-col gap-5 p-5">
        <div>
          <h2 className="font-sans text-xl font-bold text-on-surface">Detection Studio</h2>
          <span className="font-mono text-[10px] text-primary-container uppercase tracking-widest mt-0.5 block font-bold">
            MODULE A — SAR ANALYTICS
          </span>
        </div>

        {/* Model & Filter Config */}
        <div className="flex flex-col gap-3 p-4 bg-surface-dim hairline-border rounded">
          <span className="font-mono text-[11px] text-primary-container uppercase tracking-wider font-bold flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">psychology</span>
            AI Architecture & Filtering
          </span>

          <div className="flex flex-col gap-1">
            <label className="font-mono text-[11px] text-on-surface-variant">Neural Network Architecture</label>
            <select
              value={modelId}
              onChange={(e) => setModelId(e.target.value)}
              className="bg-surface-container-high border border-outline-variant text-on-surface font-mono text-xs p-2 rounded focus:outline-none focus:border-primary-container cursor-pointer"
            >
              <option value="unet_sar_v1">PyTorch SAR Multi-Class U-Net</option>
              <option value="hybrid_texture_v1">Hybrid GLCM Texture & Adaptive Otsu</option>
            </select>
          </div>

          <div className="flex flex-col gap-1">
            <label className="font-mono text-[11px] text-on-surface-variant">Speckle Reduction Filter</label>
            <select
              value={filterType}
              onChange={(e) => setFilterType(e.target.value)}
              className="bg-surface-container-high border border-outline-variant text-on-surface font-mono text-xs p-2 rounded focus:outline-none focus:border-primary-container cursor-pointer"
            >
              <option value="lee">Enhanced Lee Adaptive Filter</option>
              <option value="frost">Frost Exponential Damping Filter</option>
              <option value="median">Median Rank-Order Filter</option>
              <option value="none">Raw Unfiltered (dB Intensity)</option>
            </select>
          </div>

          <div className="flex flex-col gap-1">
            <div className="flex justify-between font-mono text-[11px]">
              <span className="text-on-surface-variant">Filter Kernel Window</span>
              <span className="text-primary-container">{filterWindow}×{filterWindow} px</span>
            </div>
            <input
              type="range"
              min="3"
              max="9"
              step="2"
              value={filterWindow}
              onChange={(e) => setFilterWindow(parseInt(e.target.value))}
              className="accent-[#00e5ff] cursor-pointer"
            />
          </div>

          <div className="flex flex-col gap-1">
            <div className="flex justify-between font-mono text-[11px]">
              <span className="text-on-surface-variant">Confidence Threshold</span>
              <span className="text-primary-container">{(confThreshold * 100).toFixed(0)}%</span>
            </div>
            <input
              type="range"
              min="0.2"
              max="0.8"
              step="0.05"
              value={confThreshold}
              onChange={(e) => setConfThreshold(parseFloat(e.target.value))}
              className="accent-[#00e5ff] cursor-pointer"
            />
          </div>

          <button
            onClick={handleRun}
            disabled={isDetecting}
            className="mt-2 w-full py-2 bg-primary-container text-[#051424] font-sans text-xs font-bold rounded flex items-center justify-center gap-2 hover:bg-primary transition-all disabled:opacity-50 cursor-pointer"
          >
            {isDetecting ? (
              <>
                <span className="w-2 h-2 rounded-full bg-[#051424] animate-ping"></span>
                <span>Segmenting SAR Scene...</span>
              </>
            ) : (
              <>
                <span className="material-symbols-outlined text-sm">play_arrow</span>
                <span>Execute Detection & Characterization</span>
              </>
            )}
          </button>
        </div>

        {/* Morphometric Results Card */}
        <div className="flex flex-col gap-3 p-4 bg-surface-dim hairline-border rounded">
          <span className="font-mono text-[11px] text-error uppercase tracking-wider font-bold flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">analytics</span>
            Physical Slick Morphometrics
          </span>

          {primarySlick ? (
            <div className="flex flex-col gap-2.5 font-mono text-xs">
              <div className="p-3 bg-surface-container hairline-border rounded flex justify-between items-center">
                <span className="text-on-surface-variant text-[11px]">Observed Surface Area:</span>
                <span className="font-sans text-lg font-bold text-error">
                  {primarySlick.area_sqkm?.toFixed(3)} km²
                </span>
              </div>

              <div className="grid grid-cols-2 gap-2">
                <div className="p-2.5 bg-surface-container hairline-border rounded">
                  <span className="text-[10px] text-on-surface-variant block">Perimeter Length</span>
                  <span className="text-on-surface font-semibold">{primarySlick.perimeter_km?.toFixed(2)} km</span>
                </div>
                <div className="p-2.5 bg-surface-container hairline-border rounded">
                  <span className="text-[10px] text-on-surface-variant block">Elongation Ratio</span>
                  <span className="text-on-surface font-semibold">{primarySlick.elongation?.toFixed(2)}×</span>
                </div>
              </div>

              {/* Weathering & Age Estimate */}
              <div className="p-3 bg-error/10 border border-error/30 rounded flex flex-col gap-1">
                <div className="flex justify-between items-center">
                  <span className="text-[10px] text-error uppercase font-bold flex items-center gap-1">
                    <span className="material-symbols-outlined text-xs">schedule</span>
                    Estimated Weathering Age
                  </span>
                  <span className="text-xs font-bold text-error">
                    ~{ageEstimate?.rough_age_hours_mean?.toFixed(1) || '4.5'} Hours
                  </span>
                </div>
                <span className="text-[10px] text-on-surface-variant">
                  Fractal Dim: {primarySlick.fractal_dimension?.toFixed(2) || '1.34'} • Ratio: {(primarySlick.area_sqkm / (primarySlick.perimeter_km || 1)).toFixed(3)}
                </span>
              </div>
            </div>
          ) : (
            <p className="text-on-surface-variant font-mono text-xs text-center py-4">
              Run detection above to extract polygon boundaries and physical metrics.
            </p>
          )}
        </div>
      </aside>
    </div>
  );
}
