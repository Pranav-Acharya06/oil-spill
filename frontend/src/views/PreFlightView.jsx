import React, { useState, useEffect } from 'react';
import { 
  ShieldCheck, 
  CheckCircle2, 
  AlertTriangle, 
  XCircle, 
  Database, 
  Radio, 
  Wind, 
  Waves, 
  Satellite,
  Compass,
  Play,
  RotateCw
} from 'lucide-react';
import LeafletMap from '../components/LeafletMap';

export default function PreFlightView({ 
  caseData, 
  validationReport, 
  onRunValidation, 
  isValidating,
  aisTracks,
  oceanCurrents,
  windData
}) {
  const [selectedCheckFilter, setSelectedCheckFilter] = useState('ALL');

  const checks = validationReport?.checks || [];
  const status = validationReport?.status || 'PENDING';
  const bbox = caseData?.bbox || [18.5, 72.0, 19.5, 73.0];
  const centerLat = (bbox[0] + bbox[2]) / 2;
  const centerLon = (bbox[1] + bbox[3]) / 2;

  const getStatusBadge = (s) => {
    if (s === 'PASSED' || s === 'PASS') {
      return <span className="badge badge-emerald"><CheckCircle2 size={12} /> PASSED</span>;
    }
    if (s === 'WARNING' || s === 'WARN') {
      return <span className="badge badge-amber"><AlertTriangle size={12} /> WARNING</span>;
    }
    return <span className="badge badge-rose"><XCircle size={12} /> FAILED</span>;
  };

  return (
    <div className="view-container">
      {/* Top Incident Summary Bar */}
      <div className="glass-panel" style={{ padding: '16px 20px', marginBottom: 20 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 14 }}>
          <div>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
              <span className="badge badge-cyan">{caseData?.case_id || 'CASE'}</span>
              <h2 style={{ fontSize: '1.2rem', fontFamily: 'var(--font-heading)', fontWeight: 700 }}>
                {caseData?.name || 'Maritime Incident Investigation'}
              </h2>
            </div>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
              <b>Coordinates:</b> [{bbox.map(n => n.toFixed(2)).join(', ')}] • <b>Incident Epoch:</b> {caseData?.target_timestamp || '—'}
            </p>
          </div>

          <div style={{ display: 'flex', gap: 10 }}>
            <button 
              className="btn btn-primary"
              onClick={onRunValidation}
              disabled={isValidating}
            >
              {isValidating ? (
                <>
                  <RotateCw size={16} className="spin-icon" />
                  <span>Validating Data Compatibility...</span>
                </>
              ) : (
                <>
                  <ShieldCheck size={16} />
                  <span>Run Pre-Flight Compatibility Checks (§2.6)</span>
                </>
              )}
            </button>
          </div>
        </div>
      </div>

      <div className="grid-main-sidebar">
        {/* Left Column: Data Compatibility Checks Checklist */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="glass-panel" style={{ padding: '20px' }}>
            <div className="section-header">
              <div>
                <h3 className="section-title">
                  <ShieldCheck size={20} color="#38bdf8" />
                  Data Compatibility Matrix (§2.6)
                </h3>
                <p className="section-subtitle">
                  Automated temporal alignment, spatial bounding box verification, and resolution compatibility
                </p>
              </div>
              <div>
                {getStatusBadge(status)}
              </div>
            </div>

            {checks.length === 0 ? (
              <div style={{ textAlign: 'center', padding: '30px 20px', color: 'var(--text-muted)' }}>
                <ShieldCheck size={40} style={{ opacity: 0.4, marginBottom: 10 }} />
                <p>No validation results yet. Click <b>"Run Pre-Flight Compatibility Checks"</b> above.</p>
              </div>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {checks.map((c, i) => (
                  <div key={i} className="glass-inset" style={{ padding: '12px 16px' }}>
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                        {c.status === 'PASSED' ? (
                          <CheckCircle2 size={16} color="#10b981" />
                        ) : c.status === 'WARNING' ? (
                          <AlertTriangle size={16} color="#f59e0b" />
                        ) : (
                          <XCircle size={16} color="#f43f5e" />
                        )}
                        <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{c.check_name}</span>
                      </div>
                      {getStatusBadge(c.status)}
                    </div>
                    <p style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 6, paddingLeft: 26 }}>
                      {c.message}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Environmental Conditions Telemetry */}
          <div className="grid-2col">
            <div className="glass-panel" style={{ padding: '16px' }}>
              <div className="section-header">
                <h4 style={{ fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: 8, color: '#38bdf8' }}>
                  <Waves size={16} /> Ocean Hydrodynamics (HYCOM)
                </h4>
              </div>
              <div className="grid-2col" style={{ gap: 10 }}>
                <div className="stat-card">
                  <span className="stat-label">Mean Current Speed</span>
                  <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                    {oceanCurrents?.mean_speed_ms?.toFixed(2) || '0.38'} m/s
                  </div>
                  <span className="stat-sub">~0.74 knots</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Drift Heading</span>
                  <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                    {oceanCurrents?.dominant_direction_deg?.toFixed(0) || '065'}° ENE
                  </div>
                  <span className="stat-sub">Advection Vector</span>
                </div>
              </div>
            </div>

            <div className="glass-panel" style={{ padding: '16px' }}>
              <div className="section-header">
                <h4 style={{ fontSize: '0.9rem', display: 'flex', alignItems: 'center', gap: 8, color: '#f59e0b' }}>
                  <Wind size={16} /> ERA5 Surface Wind
                </h4>
              </div>
              <div className="grid-2col" style={{ gap: 10 }}>
                <div className="stat-card">
                  <span className="stat-label">10m Wind Speed</span>
                  <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                    {windData?.mean_speed_ms?.toFixed(1) || '6.2'} m/s
                  </div>
                  <span className="stat-sub">Beaufort 4 (Moderate)</span>
                </div>
                <div className="stat-card">
                  <span className="stat-label">Wind Direction</span>
                  <div className="stat-value" style={{ fontSize: '1.1rem' }}>
                    {windData?.dominant_direction_deg?.toFixed(0) || '245'}° WSW
                  </div>
                  <span className="stat-sub">Leeway Factor: 0.03</span>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Spatial Scene Map & Ingestion Summary */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
          <div className="glass-panel" style={{ padding: '16px' }}>
            <div className="section-header" style={{ marginBottom: 12 }}>
              <h3 className="section-title">
                <Compass size={18} color="#38bdf8" />
                AOI Geolocation & AIS Tracks
              </h3>
              <span className="badge badge-cyan">
                {aisTracks?.features?.length || 0} Vessels In Range
              </span>
            </div>

            <LeafletMap 
              center={[centerLat, centerLon]}
              zoom={9}
              bbox={bbox}
              aisTracks={aisTracks}
              height="380px"
            />

            <div style={{ display: 'flex', justifyContent: 'space-between', marginTop: 12, fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
              <span>🟦 SAR Bounding Box Envelope</span>
              <span>🚢 AIS Marine Traffic Corridors</span>
            </div>
          </div>

          <div className="glass-panel" style={{ padding: '16px' }}>
            <h4 style={{ fontSize: '0.85rem', fontWeight: 600, color: 'var(--text-primary)', marginBottom: 10, display: 'flex', alignItems: 'center', gap: 8 }}>
              <Database size={16} color="#a855f7" /> Spatial Storage Engine Status
            </h4>
            <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', display: 'flex', flexDirection: 'column', gap: 6 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Spatial Index Type:</span>
                <b style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>SQLite Spatialite / R-Tree</b>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Spatial Reference:</span>
                <b style={{ color: 'var(--text-primary)', fontFamily: 'var(--font-mono)' }}>EPSG:4326 (WGS84)</b>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>PostGIS DDL Ready:</span>
                <b style={{ color: '#10b981', fontFamily: 'var(--font-mono)' }}>AVAILABLE (dual engine)</b>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
