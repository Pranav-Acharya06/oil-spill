import React, { useState } from 'react';
import { 
  Satellite, 
  Cpu, 
  Sliders, 
  Layers, 
  Activity, 
  Sparkles, 
  Clock, 
  Maximize2,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import LeafletMap from '../components/LeafletMap';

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
  const [maskOpacity, setMaskOpacity] = useState(0.75);
  const [viewMode, setViewMode] = useState('blend'); // 'blend', 'raw', 'mask', 'map'

  const bbox = caseData?.bbox || [18.5, 72.0, 19.5, 73.0];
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
    <div className="view-container">
      {/* Top Controls Header */}
      <div className="glass-panel" style={{ padding: '16px 20px', marginBottom: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
          <div>
            <h2 style={{ fontSize: '1.2rem', fontFamily: 'var(--font-heading)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 10 }}>
              <Satellite size={22} color="#38bdf8" />
              SAR Multi-Class Spill Detection Studio
            </h2>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
              Sentinel-1 C-band SAR speckle suppression, deep neural semantic segmentation & morphometric characterization
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button 
              className="btn btn-cyan"
              onClick={handleRun}
              disabled={isDetecting}
            >
              {isDetecting ? (
                <>
                  <div className="radar-pulse-container" style={{ width: 14, height: 14 }}>
                    <div className="radar-dot" style={{ background: '#04101c' }}></div>
                    <div className="radar-ring" style={{ borderColor: '#04101c' }}></div>
                  </div>
                  <span>Running AI Segmentation...</span>
                </>
              ) : (
                <>
                  <Sparkles size={16} />
                  <span>Execute SAR Detection & Polygon Extraction</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      <div className="grid-sidebar-layout">
        {/* Left Column: Model & Filter Configuration */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="glass-panel" style={{ padding: '18px' }}>
            <h3 className="section-title" style={{ fontSize: '0.95rem', marginBottom: 14 }}>
              <Cpu size={16} color="#a855f7" /> AI Architecture Selection
            </h3>

            <div className="form-group">
              <label className="form-label">Neural Network Model</label>
              <select 
                className="form-select"
                value={modelId}
                onChange={(e) => setModelId(e.target.value)}
              >
                <option value="unet_sar_v1">PyTorch U-Net (ResNet34 Backbone)</option>
                <option value="deeplabv3_sar_v1">DeepLabV3+ (Atrous Spatial Pyramid)</option>
                <option value="hybrid_otsu_texture">Hybrid Texture + Adaptive Otsu Fallback</option>
              </select>
            </div>

            <div className="form-group">
              <label className="form-label">Speckle Reduction Filter</label>
              <select 
                className="form-select"
                value={filterType}
                onChange={(e) => setFilterType(e.target.value)}
              >
                <option value="lee">Enhanced Lee Adaptive Filter</option>
                <option value="frost">Frost Exponential Damping Filter</option>
                <option value="median">Median Rank-Order Filter</option>
                <option value="none">Raw Unfiltered (dB Only)</option>
              </select>
            </div>

            <div className="form-group">
              <div className="form-label">
                <span>Kernel Window Size</span>
                <span style={{ color: 'var(--accent-cyan)' }}>{filterWindow}x{filterWindow} px</span>
              </div>
              <input 
                type="range" 
                min="3" 
                max="9" 
                step="2"
                value={filterWindow} 
                onChange={(e) => setFilterWindow(e.target.value)}
                className="form-range" 
              />
            </div>

            <div className="form-group">
              <div className="form-label">
                <span>Confidence Threshold</span>
                <span style={{ color: 'var(--accent-cyan)' }}>{(confThreshold * 100).toFixed(0)}%</span>
              </div>
              <input 
                type="range" 
                min="0.2" 
                max="0.8" 
                step="0.05"
                value={confThreshold} 
                onChange={(e) => setConfThreshold(e.target.value)}
                className="form-range" 
              />
            </div>
          </div>

          {/* Morphometric Characterization Results */}
          <div className="glass-panel" style={{ padding: '18px' }}>
            <h3 className="section-title" style={{ fontSize: '0.95rem', marginBottom: 14 }}>
              <Activity size={16} color="#f43f5e" /> Spill Physical Characterization
            </h3>

            {primarySlick ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                <div className="stat-card">
                  <span className="stat-label">Observed Slick Area</span>
                  <div className="stat-value" style={{ color: '#f43f5e' }}>
                    {primarySlick.area_sqkm?.toFixed(3)} km²
                  </div>
                  <span className="stat-sub">({(primarySlick.area_sqkm * 100).toFixed(1)} Hectares)</span>
                </div>

                <div className="grid-2col" style={{ gap: 8 }}>
                  <div className="stat-card">
                    <span className="stat-label">Perimeter</span>
                    <div className="stat-value" style={{ fontSize: '1.05rem' }}>
                      {primarySlick.perimeter_km?.toFixed(2)} km
                    </div>
                  </div>
                  <div className="stat-card">
                    <span className="stat-label">Elongation</span>
                    <div className="stat-value" style={{ fontSize: '1.05rem' }}>
                      {primarySlick.elongation?.toFixed(2)}x
                    </div>
                  </div>
                </div>

                {/* Weathering & Age Estimate Badge */}
                {ageEstimate && (
                  <div className="glass-inset" style={{ padding: '12px', borderLeft: '3px solid #f59e0b' }}>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 6, marginBottom: 4 }}>
                      <Clock size={14} color="#f59e0b" />
                      <span style={{ fontSize: '0.75rem', fontWeight: 700, color: '#f59e0b', textTransform: 'uppercase' }}>
                        Weathering Age Estimate (§2.2)
                      </span>
                    </div>
                    <div style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                      ~{ageEstimate.rough_age_hours_mean?.toFixed(1)} Hours
                    </div>
                    <div style={{ fontSize: '0.72rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                      Range: [{ageEstimate.age_window_hours?.[0]?.toFixed(1)}h – {ageEstimate.age_window_hours?.[1]?.toFixed(1)}h] • Fractal Dim: {primarySlick.fractal_dimension?.toFixed(2)}
                    </div>
                  </div>
                )}
              </div>
            ) : (
              <div style={{ textAlign: 'center', padding: '24px 10px', color: 'var(--text-muted)', fontSize: '0.8rem' }}>
                Run detection to extract slick polygon morphometrics and weathering age estimation.
              </div>
            )}
          </div>
        </div>

        {/* Right Column: Multi-Class Radar & Mask Inspector */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          <div className="glass-panel" style={{ padding: '16px' }}>
            <div className="section-header" style={{ marginBottom: 12 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                <h3 className="section-title">
                  <Layers size={18} color="#38bdf8" />
                  SAR Radar & AI Semantic Mask Inspector
                </h3>
                <div style={{ display: 'flex', gap: 6 }}>
                  {['blend', 'raw', 'mask', 'map'].map((mode) => (
                    <button
                      key={mode}
                      className={`btn btn-ghost ${viewMode === mode ? 'active' : ''}`}
                      style={{ 
                        padding: '4px 10px', 
                        fontSize: '0.75rem',
                        background: viewMode === mode ? 'rgba(56, 189, 248, 0.2)' : undefined,
                        borderColor: viewMode === mode ? '#38bdf8' : undefined
                      }}
                      onClick={() => setViewMode(mode)}
                    >
                      {mode.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>

              {viewMode === 'blend' && (
                <div style={{ display: 'flex', alignItems: 'center', gap: 10, width: 200 }}>
                  <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)' }}>Mask Opacity</span>
                  <input 
                    type="range"
                    min="0"
                    max="1"
                    step="0.05"
                    value={maskOpacity}
                    onChange={(e) => setMaskOpacity(parseFloat(e.target.value))}
                    className="form-range"
                  />
                </div>
              )}
            </div>

            {/* Radar / Mask Visualizer Display */}
            {viewMode === 'map' ? (
              <LeafletMap 
                center={[centerLat, centerLon]}
                zoom={10}
                bbox={bbox}
                spillPolygons={spillPolygons}
                height="460px"
              />
            ) : (
              <div style={{ 
                position: 'relative', 
                height: '460px', 
                background: '#040813', 
                borderRadius: 'var(--radius-md)', 
                overflow: 'hidden',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                border: '1px solid var(--border-glass)'
              }}>
                {/* Raw SAR Preview Image */}
                {(viewMode === 'raw' || viewMode === 'blend') && (
                  <img 
                    src={`/api/v1/cases/${caseId}/sar/preview`}
                    alt="Raw SAR Intensity"
                    style={{ 
                      maxWidth: '100%', 
                      maxHeight: '100%', 
                      objectFit: 'contain',
                      filter: 'contrast(1.15) brightness(0.95)'
                    }}
                  />
                )}

                {/* Segmented Mask Overlay */}
                {(viewMode === 'mask' || viewMode === 'blend') && (
                  <img 
                    src={`/api/v1/detection/${caseId}/mask-image`}
                    alt="AI Segmentation Mask"
                    onError={(e) => { e.target.style.display = 'none'; }}
                    style={{ 
                      position: viewMode === 'blend' ? 'absolute' : 'relative',
                      top: 0,
                      left: 0,
                      width: '100%',
                      height: '100%',
                      objectFit: 'contain',
                      opacity: viewMode === 'blend' ? maskOpacity : 1.0,
                      pointerEvents: 'none'
                    }}
                  />
                )}

                {/* Fallback placeholder if not yet generated */}
                {!detectionData && (
                  <div style={{ position: 'absolute', color: 'var(--text-muted)', textAlign: 'center', padding: 20 }}>
                    <p style={{ fontSize: '0.85rem' }}>Click "Execute SAR Detection" to run neural segmentation.</p>
                  </div>
                )}
              </div>
            )}

            {/* Multi-Class Legend */}
            <div style={{ 
              display: 'flex', 
              alignItems: 'center', 
              justifyContent: 'center', 
              gap: 18, 
              marginTop: 14, 
              fontSize: '0.75rem',
              flexWrap: 'wrap'
            }}>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 2, background: '#0f2043' }}></span>
                <span>Sea Surface (0)</span>
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 2, background: '#eb2d2d', boxShadow: '0 0 6px rgba(235,45,45,0.6)' }}></span>
                <b style={{ color: '#fb7185' }}>Oil Spill Slick (1)</b>
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 2, background: '#8e44ad' }}></span>
                <span>Look-alike (2)</span>
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 2, background: '#f1c40f' }}></span>
                <span>Vessel / Ship (3)</span>
              </span>
              <span style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                <span style={{ width: 12, height: 12, borderRadius: 2, background: '#d3a86b' }}></span>
                <span>Land Mask (4)</span>
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
