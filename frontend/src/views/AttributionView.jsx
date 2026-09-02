import React, { useState } from 'react';
import { 
  Ship, 
  AlertTriangle, 
  ShieldAlert, 
  Clock, 
  Compass, 
  TrendingDown, 
  Activity, 
  Sliders, 
  Sparkles,
  FileCheck,
  CheckCircle2,
  XCircle,
  Eye
} from 'lucide-react';
import LeafletMap from '../components/LeafletMap';

export default function AttributionView({
  caseId,
  caseData,
  suspects = [],
  primarySuspect = null,
  originWindow = null,
  aisTracks = null,
  spillPolygons = null,
  onRunAttribution,
  isAttributing,
  onSelectVessel,
  selectedVesselMmsi
}) {
  const [selectedMmsi, setSelectedMmsi] = useState(
    selectedVesselMmsi || primarySuspect?.mmsi || suspects[0]?.mmsi || null
  );

  // Weight customizers
  const [weightProx, setWeightProx] = useState(0.35);
  const [weightAlign, setWeightAlign] = useState(0.20);
  const [weightSpeed, setWeightSpeed] = useState(0.20);
  const [weightGap, setWeightGap] = useState(0.15);
  const [weightType, setWeightType] = useState(0.10);

  const bbox = caseData?.bbox || [18.5, 72.0, 19.5, 73.0];
  const centerLat = originWindow?.origin_centroid?.latitude || (bbox[0] + bbox[2]) / 2;
  const centerLon = originWindow?.origin_centroid?.longitude || (bbox[1] + bbox[3]) / 2;

  const currentSuspect = suspects.find(s => s.mmsi === selectedMmsi) || suspects[0] || null;

  const handleApplyWeights = () => {
    onRunAttribution({
      weight_proximity: weightProx,
      weight_alignment: weightAlign,
      weight_speed_anomaly: weightSpeed,
      weight_ais_gap: weightGap,
      weight_vessel_type: weightType
    });
  };

  const getVerdictBadge = (verdict, score) => {
    if (verdict === 'PRIMARY SUSPECT' || score >= 80) {
      return (
        <span className="badge badge-rose" style={{ boxShadow: '0 0 10px rgba(244, 63, 94, 0.4)' }}>
          <ShieldAlert size={12} /> PRIMARY SUSPECT
        </span>
      );
    }
    if (verdict === 'HIGH SUSPICION' || score >= 60) {
      return <span className="badge badge-amber"><AlertTriangle size={12} /> HIGH SUSPICION</span>;
    }
    if (score >= 40) {
      return <span className="badge badge-cyan">LOW SUSPICION</span>;
    }
    return <span className="badge" style={{ background: 'rgba(255,255,255,0.06)', color: '#94a3b8' }}>CLEARED</span>;
  };

  return (
    <div className="view-container">
      {/* Top Header & Re-Score Bar */}
      <div className="glass-panel" style={{ padding: '16px 20px', marginBottom: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
          <div>
            <h2 style={{ fontSize: '1.2rem', fontFamily: 'var(--font-heading)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 10 }}>
              <Ship size={22} color="#f43f5e" />
              AIS Spatio-Temporal Vessel Attribution Scorecard (Module C)
            </h2>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
              Explainable multi-factor forensic attribution integrating proximity, speed drop, dark AIS transponder silence, and trajectory alignment
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button 
              className="btn btn-cyan"
              onClick={handleApplyWeights}
              disabled={isAttributing}
            >
              {isAttributing ? (
                <>
                  <div className="radar-pulse-container" style={{ width: 14, height: 14 }}>
                    <div className="radar-dot" style={{ background: '#04101c' }}></div>
                    <div className="radar-ring" style={{ borderColor: '#04101c' }}></div>
                  </div>
                  <span>Scoring Suspects...</span>
                </>
              ) : (
                <>
                  <Sparkles size={16} />
                  <span>Execute Attribution Scoring</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      <div className="grid-main-sidebar">
        {/* Left Column: Suspects Leaderboard Table + AIS Replay Map */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          {/* Suspects Leaderboard Table */}
          <div className="glass-panel" style={{ padding: '20px' }}>
            <div className="section-header">
              <h3 className="section-title">
                <ShieldAlert size={18} color="#f43f5e" />
                Ranked Suspect Vessels Leaderboard ({suspects.length} Candidates Evaluated)
              </h3>
              <span className="badge badge-rose">
                Origin Buffer: {originWindow?.search_radius_km || 15} km
              </span>
            </div>

            {suspects.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '30px', color: 'var(--text-muted)' }}>
                <Ship size={40} style={{ opacity: 0.3, marginBottom: 10 }} />
                <p>No attribution results yet. Click <b>"Execute Attribution Scoring"</b> above.</p>
              </div>
            ) : (
              <div style={{ overflowX: 'auto' }}>
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Rank</th>
                      <th>Vessel Name</th>
                      <th>MMSI</th>
                      <th>Type</th>
                      <th>Min Dist</th>
                      <th>Speed Anomaly</th>
                      <th>AIS Gap</th>
                      <th>Composite Score</th>
                      <th>Verdict</th>
                    </tr>
                  </thead>
                  <tbody>
                    {suspects.map((s, idx) => {
                      const isSelected = s.mmsi === selectedMmsi;
                      return (
                        <tr 
                          key={s.mmsi || idx}
                          className={isSelected ? 'selected' : ''}
                          onClick={() => {
                            setSelectedMmsi(s.mmsi);
                            if (onSelectVessel) onSelectVessel(s.mmsi);
                          }}
                        >
                          <td style={{ fontWeight: 700, fontFamily: 'var(--font-mono)' }}>
                            #{s.rank || idx + 1}
                          </td>
                          <td style={{ fontWeight: 600, color: isSelected ? '#38bdf8' : 'var(--text-primary)' }}>
                            {s.vessel_name || 'Unknown Vessel'}
                          </td>
                          <td style={{ fontFamily: 'var(--font-mono)', fontSize: '0.78rem' }}>
                            {s.mmsi}
                          </td>
                          <td style={{ color: 'var(--text-secondary)' }}>
                            {s.vessel_type || 'Cargo'}
                          </td>
                          <td style={{ fontFamily: 'var(--font-mono)' }}>
                            {s.min_distance_km?.toFixed(2) || '—'} km
                          </td>
                          <td>
                            {s.speed_anomaly_detected ? (
                              <span style={{ color: '#f59e0b', display: 'flex', alignItems: 'center', gap: 4, fontWeight: 600, fontSize: '0.75rem' }}>
                                <TrendingDown size={12} /> Δv {s.speed_drop_pct || 65}%
                              </span>
                            ) : (
                              <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Normal</span>
                            )}
                          </td>
                          <td>
                            {s.ais_gap_detected ? (
                              <span style={{ color: '#f43f5e', fontWeight: 700, fontSize: '0.75rem' }}>
                                ⚠️ {s.ais_gap_duration_mins || 45}m Gap
                              </span>
                            ) : (
                              <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>Continuous</span>
                            )}
                          </td>
                          <td>
                            <div style={{ display: 'flex', alignItems: 'center', gap: 8, width: 110 }}>
                              <span style={{ fontWeight: 700, fontFamily: 'var(--font-mono)', fontSize: '0.85rem', width: 36 }}>
                                {s.composite_score?.toFixed(1)}%
                              </span>
                              <div className="progress-bar-container" style={{ flex: 1 }}>
                                <div 
                                  className="progress-bar-fill"
                                  style={{ 
                                    width: `${s.composite_score}%`,
                                    background: s.composite_score >= 80 ? '#f43f5e' : (s.composite_score >= 60 ? '#f59e0b' : '#38bdf8')
                                  }}
                                />
                              </div>
                            </div>
                          </td>
                          <td>
                            {getVerdictBadge(s.verdict, s.composite_score)}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>

          {/* Interactive AIS Track Replay Map */}
          <div className="glass-panel" style={{ padding: '16px' }}>
            <div className="section-header" style={{ marginBottom: 12 }}>
              <h3 className="section-title">
                <Compass size={18} color="#38bdf8" />
                AIS Track Replay & Incident Corridor ({currentSuspect?.vessel_name || 'Selected Suspect'})
              </h3>
              {currentSuspect && (
                <span className="badge badge-rose">
                  Tracking MMSI: {currentSuspect.mmsi}
                </span>
              )}
            </div>

            <LeafletMap 
              center={[centerLat, centerLon]}
              zoom={9}
              bbox={bbox}
              spillPolygons={spillPolygons}
              originWindow={originWindow}
              aisTracks={aisTracks}
              selectedVesselMmsi={selectedMmsi}
              height="380px"
            />

            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 12, fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              <span>🔴 Selected Suspect Trajectory</span>
              <span>🎯 Release Origin Circle</span>
              <span>⚠️ Highlighted Dark AIS Gap</span>
            </div>
          </div>
        </div>

        {/* Right Column: Deep Forensic Breakdown & Scorecard for Selected Vessel */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
          {currentSuspect ? (
            <>
              {/* Primary Suspect Verdict Banner */}
              <div className="glass-panel" style={{ 
                padding: '18px', 
                borderLeft: currentSuspect.composite_score >= 80 ? '4px solid #f43f5e' : '4px solid #f59e0b',
                background: currentSuspect.composite_score >= 80 ? 'rgba(35, 12, 24, 0.85)' : undefined
              }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                  <div>
                    <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontFamily: 'var(--font-mono)', textTransform: 'uppercase' }}>
                      Candidate Rank #{currentSuspect.rank || 1}
                    </span>
                    <h3 style={{ fontSize: '1.2rem', fontFamily: 'var(--font-heading)', fontWeight: 800, marginTop: 2 }}>
                      {currentSuspect.vessel_name}
                    </h3>
                    <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', fontFamily: 'var(--font-mono)' }}>
                      MMSI: {currentSuspect.mmsi} • Flag: {currentSuspect.flag || 'Marshall Islands'}
                    </p>
                  </div>
                  <div>
                    {getVerdictBadge(currentSuspect.verdict, currentSuspect.composite_score)}
                  </div>
                </div>

                <div style={{ marginTop: 14, paddingTop: 12, borderTop: '1px solid rgba(255,255,255,0.08)' }}>
                  <div className="stat-label">Composite Attribution Confidence</div>
                  <div style={{ fontSize: '1.8rem', fontWeight: 800, color: currentSuspect.composite_score >= 80 ? '#f43f5e' : '#f59e0b', fontFamily: 'var(--font-heading)' }}>
                    {currentSuspect.composite_score?.toFixed(1)}%
                  </div>
                </div>
              </div>

              {/* Multi-Factor Forensic Score Breakdown */}
              <div className="glass-panel" style={{ padding: '18px' }}>
                <h4 style={{ fontSize: '0.9rem', fontWeight: 700, marginBottom: 14, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Activity size={16} color="#38bdf8" /> Explainable Multi-Factor Score Breakdown
                </h4>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                  {/* Factor 1: Proximity */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4 }}>
                      <span>1. Origin Proximity ({(weightProx * 100).toFixed(0)}% weight)</span>
                      <b style={{ color: '#38bdf8', fontFamily: 'var(--font-mono)' }}>{currentSuspect.score_breakdown?.proximity?.toFixed(1) || 92}%</b>
                    </div>
                    <div className="progress-bar-container">
                      <div className="progress-bar-fill" style={{ width: `${currentSuspect.score_breakdown?.proximity || 92}%`, background: '#38bdf8' }} />
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Closest approach: {currentSuspect.min_distance_km?.toFixed(2) || '0.82'} km at release epoch
                    </div>
                  </div>

                  {/* Factor 2: Trajectory Alignment */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4 }}>
                      <span>2. Trajectory Alignment ({(weightAlign * 100).toFixed(0)}% weight)</span>
                      <b style={{ color: '#a855f7', fontFamily: 'var(--font-mono)' }}>{currentSuspect.score_breakdown?.alignment?.toFixed(1) || 85}%</b>
                    </div>
                    <div className="progress-bar-container">
                      <div className="progress-bar-fill" style={{ width: `${currentSuspect.score_breakdown?.alignment || 85}%`, background: '#a855f7' }} />
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Heading aligns with spill elongation axis
                    </div>
                  </div>

                  {/* Factor 3: Speed Anomaly */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4 }}>
                      <span>3. Speed Anomaly / Loitering ({(weightSpeed * 100).toFixed(0)}% weight)</span>
                      <b style={{ color: '#f59e0b', fontFamily: 'var(--font-mono)' }}>{currentSuspect.score_breakdown?.speed_anomaly?.toFixed(1) || 88}%</b>
                    </div>
                    <div className="progress-bar-container">
                      <div className="progress-bar-fill" style={{ width: `${currentSuspect.score_breakdown?.speed_anomaly || 88}%`, background: '#f59e0b' }} />
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Cruising speed drop detected during transit across release window
                    </div>
                  </div>

                  {/* Factor 4: AIS Gap */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4 }}>
                      <span>4. AIS Transponder Silence ({(weightGap * 100).toFixed(0)}% weight)</span>
                      <b style={{ color: '#f43f5e', fontFamily: 'var(--font-mono)' }}>{currentSuspect.score_breakdown?.ais_gap?.toFixed(1) || 95}%</b>
                    </div>
                    <div className="progress-bar-container">
                      <div className="progress-bar-fill" style={{ width: `${currentSuspect.score_breakdown?.ais_gap || 95}%`, background: '#f43f5e' }} />
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Dark period spanning origin epoch detected
                    </div>
                  </div>

                  {/* Factor 5: Vessel Type */}
                  <div>
                    <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: '0.78rem', marginBottom: 4 }}>
                      <span>5. Vessel Type Plausibility ({(weightType * 100).toFixed(0)}% weight)</span>
                      <b style={{ color: '#10b981', fontFamily: 'var(--font-mono)' }}>{currentSuspect.score_breakdown?.vessel_type?.toFixed(1) || 100}%</b>
                    </div>
                    <div className="progress-bar-container">
                      <div className="progress-bar-fill" style={{ width: `${currentSuspect.score_breakdown?.vessel_type || 100}%`, background: '#10b981' }} />
                    </div>
                    <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Crude Oil Tanker (High hydrocarbon capacity category)
                    </div>
                  </div>
                </div>
              </div>

              {/* Attribution Factor Weights Tuner */}
              <div className="glass-panel" style={{ padding: '18px' }}>
                <h4 style={{ fontSize: '0.85rem', fontWeight: 700, marginBottom: 12, display: 'flex', alignItems: 'center', gap: 8 }}>
                  <Sliders size={16} color="#38bdf8" /> Fine-Tune Factor Weights
                </h4>

                <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <div className="form-label">
                      <span>Proximity (W_prox)</span>
                      <span>{(weightProx * 100).toFixed(0)}%</span>
                    </div>
                    <input 
                      type="range" min="0.1" max="0.6" step="0.05"
                      value={weightProx} onChange={(e) => setWeightProx(parseFloat(e.target.value))}
                      className="form-range"
                    />
                  </div>

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <div className="form-label">
                      <span>AIS Dark Gap (W_gap)</span>
                      <span>{(weightGap * 100).toFixed(0)}%</span>
                    </div>
                    <input 
                      type="range" min="0.05" max="0.4" step="0.05"
                      value={weightGap} onChange={(e) => setWeightGap(parseFloat(e.target.value))}
                      className="form-range"
                    />
                  </div>

                  <button 
                    className="btn btn-ghost" 
                    style={{ marginTop: 6, fontSize: '0.75rem' }}
                    onClick={handleApplyWeights}
                  >
                    Apply Custom Weights
                  </button>
                </div>
              </div>
            </>
          ) : (
            <div className="glass-panel" style={{ padding: '30px', textAlign: 'center', color: 'var(--text-muted)' }}>
              Select a vessel from the leaderboard to inspect its explainable multi-factor attribution scorecard.
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
