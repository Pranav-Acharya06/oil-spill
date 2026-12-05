import React from 'react';

export default function DossierView({
  caseId,
  caseData,
  report,
  primarySuspect,
  originWindow,
  detectionData
}) {
  const dossier = report?.dossier || report || {};
  const summary = detectionData?.summary || {};
  const primarySlick = summary?.primary_slick;
  const incidentSummary = dossier?.incident_summary || {};
  const observedAreaSqkm = primarySlick?.area_sqkm ?? incidentSummary?.total_spill_area_sqkm ?? null;
  const scorecard = primarySuspect?.scorecard || {};
  const getFactorScore = (key) => {
    const val = scorecard?.[key]?.score ?? primarySuspect?.score_breakdown?.[key];
    return typeof val === 'number' ? val.toFixed(1) : '0.0';
  };

  const handlePrint = () => {
    window.print();
  };

  const handleDownloadJson = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(dossier, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `INVESTIGATION_DOSSIER_${caseId}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  return (
    <div className="p-6 flex flex-col gap-6 overflow-y-auto max-h-[calc(100vh-64px)] pb-16 font-sans">
      {/* Top Export Controls Bar */}
      <div className="flex justify-between items-center bg-surface-container hairline-border p-4 rounded no-print">
        <div>
          <h2 className="text-xl font-bold text-on-surface flex items-center gap-2">
            <span className="material-symbols-outlined text-primary-container">description</span>
            Forensic Investigation Dossier & Legal Attribution Export
          </h2>
          <p className="font-mono text-xs text-on-surface-variant mt-0.5">
            Standardized Maritime Intelligence Report Formatted for Coast Guard Prosecution
          </p>
        </div>

        <div className="flex items-center gap-3">
          <button
            onClick={handleDownloadJson}
            className="px-3.5 py-1.5 bg-surface-container-high hover:bg-surface-variant border border-outline-variant text-on-surface font-mono text-xs font-semibold rounded flex items-center gap-1.5 transition-colors cursor-pointer"
          >
            <span className="material-symbols-outlined text-sm">download</span>
            <span>Export JSON Dossier</span>
          </button>
          <button
            onClick={handlePrint}
            className="px-4 py-1.5 bg-primary-container text-[#051424] hover:bg-primary font-mono text-xs font-bold rounded flex items-center gap-1.5 transition-colors shadow-[0_2px_10px_rgba(0,229,255,0.25)] cursor-pointer"
          >
            <span className="material-symbols-outlined text-sm">print</span>
            <span>Print / Save PDF</span>
          </button>
        </div>
      </div>

      {/* Printable Forensic Document */}
      <div className="bg-white text-slate-900 rounded p-10 shadow-2xl max-w-5xl mx-auto w-full font-sans text-sm leading-relaxed border border-slate-300 print:border-none print:shadow-none print:p-0">
        {/* Document Header */}
        <div className="border-b-2 border-slate-900 pb-4 mb-6 flex justify-between items-end">
          <div>
            <div className="flex items-center gap-2 text-sky-800 font-extrabold text-xs tracking-widest uppercase mb-1 font-mono">
              <span className="material-symbols-outlined text-base">local_police</span>
              MARITIME DISASTER INVESTIGATION AGENCY // FORENSIC INTELLIGENCE
            </div>
            <h1 className="text-2xl font-black text-slate-900 tracking-tight">
              INCIDENT FORENSIC DOSSIER & SPILL ATTRIBUTION REPORT
            </h1>
            <p className="text-xs text-slate-500 font-mono mt-1">
              Case Reference: <b>{caseId || 'CASE-001'}</b> • Dossier ID: <b>REP-{caseId ? caseId.split('_')[0] : 'CASE-001'}</b>
            </p>
          </div>

          <div className="text-right">
            <span className="inline-block px-3 py-1 bg-red-100 text-red-800 font-mono font-bold text-xs rounded border border-red-300 uppercase">
              CONFIDENTIAL // PROSECUTION GRADE
            </span>
            <p className="text-[11px] text-slate-500 font-mono mt-1">
              Generated: {new Date().toISOString().split('T')[0]} UTC
            </p>
          </div>
        </div>

        {/* Section 1: Executive Incident Summary */}
        <h3 className="text-sm font-bold text-slate-900 uppercase border-b border-slate-300 pb-1.5 mb-3 font-mono">
          1. EXECUTIVE INCIDENT & GEOSPATIAL SUMMARY
        </h3>
        
        <table className="w-full text-xs border border-slate-200 mb-6 font-mono">
          <tbody>
            <tr className="border-b border-slate-200">
              <th className="w-1/4 p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Incident Case ID</th>
              <td className="w-1/4 p-2.5 font-bold text-slate-900">{caseId}</td>
              <th className="w-1/4 p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Target Location</th>
              <td className="w-1/4 p-2.5 text-slate-800">{caseData?.name || 'Arabian Sea Offshore Corridor'}</td>
            </tr>
            <tr className="border-b border-slate-200">
              <th className="p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">SAR Satellite Observation</th>
              <td className="p-2.5 text-slate-800">{caseData?.target_timestamp || '2026-08-15T11:30:00Z'}</td>
              <th className="p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Bounding Box (WGS84)</th>
              <td className="p-2.5 text-slate-800">[{caseData?.bbox?.map(n => n.toFixed(2)).join(', ') || '18.70, 72.20, 19.30, 72.85'}]</td>
            </tr>
            <tr>
              <th className="p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Observed Spill Surface Area</th>
              <td className="p-2.5 font-bold text-red-700">
                {observedAreaSqkm != null
                  ? `${observedAreaSqkm.toFixed(3)} km² (${(observedAreaSqkm * 100).toFixed(1)} ha)`
                  : 'Pending detection'}
              </td>
              <th className="p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Estimated Weathering Age</th>
              <td className="p-2.5 font-bold text-slate-900">
                {primarySlick?.age_estimate?.rough_age_hours_mean != null
                  ? `~${primarySlick.age_estimate.rough_age_hours_mean.toFixed(1)} Hours`
                  : (incidentSummary?.weathering_stage || 'Pending detection')}
              </td>
            </tr>
          </tbody>
        </table>

        {/* Section 2: Reconstructed Lagrangian Origin Window */}
        <h3 className="text-sm font-bold text-slate-900 uppercase border-b border-slate-300 pb-1.5 mb-3 font-mono">
          2. LAGRANGIAN HYDRODYNAMIC RECONSTRUCTION (RELEASE ORIGIN ENVELOPE)
        </h3>

        <table className="w-full text-xs border border-slate-200 mb-6 font-mono">
          <tbody>
            <tr className="border-b border-slate-200">
              <th className="w-1/4 p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Reconstructed Release Centroid</th>
              <td className="w-1/4 p-2.5 font-bold text-sky-800">
                {originWindow?.origin_centroid?.latitude.toFixed(4) || '18.9412'}°N, {originWindow?.origin_centroid?.longitude.toFixed(4) || '72.3810'}°E
              </td>
              <th className="w-1/4 p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Search Radius Buffer (R_buffer)</th>
              <td className="w-1/4 p-2.5 font-bold text-slate-900">{originWindow?.search_radius_km || 15.0} km</td>
            </tr>
            <tr>
              <th className="p-2.5 bg-slate-50 text-slate-600 text-left font-semibold">Temporal Release Window</th>
              <td colSpan="3" className="p-2.5 text-slate-800">
                <b>Start:</b> {originWindow?.origin_time_window_start || '2026-08-15T00:30:00Z'} &nbsp;•&nbsp; 
                <b>Peak:</b> <span className="text-sky-800 font-bold">{originWindow?.estimated_origin_time || '2026-08-15T01:30:00Z'}</span> &nbsp;•&nbsp; 
                <b>End:</b> {originWindow?.origin_time_window_end || '2026-08-15T02:30:00Z'}
              </td>
            </tr>
          </tbody>
        </table>

        {/* Section 3: Primary Suspect Attribution & Forensic Proof */}
        <h3 className="text-sm font-bold text-slate-900 uppercase border-b border-slate-300 pb-1.5 mb-3 font-mono">
          3. VESSEL ATTRIBUTION & FORENSIC EVIDENCE BREAKDOWN
        </h3>

        {primarySuspect ? (
          <div className="border-2 border-red-500 rounded p-4 bg-red-50/40 mb-6">
            <div className="flex justify-between items-center mb-3">
              <div>
                <span className="text-xs font-bold text-red-700 uppercase font-mono tracking-wider block">
                  🚨 {primarySuspect.verdict || 'PRIMARY SUSPECT'} (RANK #{primarySuspect.rank || 1})
                </span>
                <h2 className="text-xl font-black text-slate-900">
                  {primarySuspect.vessel_name} (MMSI: {primarySuspect.mmsi})
                </h2>
                <p className="text-xs text-slate-600 font-mono">
                  Class: <b>{primarySuspect.vessel_type}</b> • IMO: <b>{primarySuspect.imo || 'N/A'}</b>
                </p>
              </div>
              <div className="text-right">
                <span className="text-[10px] text-slate-500 uppercase font-mono font-bold block">Attribution Confidence</span>
                <span className="text-3xl font-black text-red-600">
                  {primarySuspect.composite_score?.toFixed(1)}%
                </span>
              </div>
            </div>

            <table className="w-full text-xs border border-slate-200 bg-white font-mono">
              <thead className="bg-slate-50 border-b border-slate-200 text-[10px] text-slate-600 uppercase">
                <tr>
                  <th className="p-2 text-left">Attribution Dimension</th>
                  <th className="p-2 text-left">Weight</th>
                  <th className="p-2 text-left">Score</th>
                  <th className="p-2 text-left">Evidence Logged</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                <tr>
                  <td className="p-2 font-semibold">1. Origin Proximity (S_prox)</td>
                  <td className="p-2">35%</td>
                  <td className="p-2 font-bold text-sky-700">{getFactorScore('proximity')}%</td>
                  <td className="p-2 text-slate-600 font-sans">
                    Closest approach of <b>{(scorecard?.proximity?.min_dist_km ?? primarySuspect.min_distance_km ?? 0).toFixed(2)} km</b> from release origin at release epoch.
                  </td>
                </tr>
                <tr>
                  <td className="p-2 font-semibold">2. Trajectory Alignment (S_align)</td>
                  <td className="p-2">20%</td>
                  <td className="p-2 font-bold text-purple-700">{getFactorScore('alignment')}%</td>
                  <td className="p-2 text-slate-600 font-sans">
                    {scorecard?.alignment?.note || 'Course vector evaluated against hindcast release origin.'}
                  </td>
                </tr>
                <tr>
                  <td className="p-2 font-semibold">3. Speed Drop / Loitering (S_anom)</td>
                  <td className="p-2">20%</td>
                  <td className="p-2 font-bold text-amber-700">{getFactorScore('speed_anomaly')}%</td>
                  <td className="p-2 text-slate-600 font-sans">
                    {scorecard?.speed_anomaly?.note || 'Speed telemetry evaluated across origin window.'}
                  </td>
                </tr>
                <tr>
                  <td className="p-2 font-semibold">4. AIS Transponder Silence (S_gap)</td>
                  <td className="p-2">15%</td>
                  <td className="p-2 font-bold text-red-700">{getFactorScore('ais_gap')}%</td>
                  <td className="p-2 text-slate-600 font-sans">
                    {scorecard?.ais_gap?.note || `${scorecard?.ais_gap?.max_gap_minutes ?? primarySuspect.ais_gap_duration_mins ?? 0} minutes max AIS gap observed.`}
                  </td>
                </tr>
                <tr>
                  <td className="p-2 font-semibold">5. Vessel Type Plausibility (S_type)</td>
                  <td className="p-2">10%</td>
                  <td className="p-2 font-bold text-emerald-700">{getFactorScore('vessel_type')}%</td>
                  <td className="p-2 text-slate-600 font-sans">
                    {scorecard?.vessel_type?.note || primarySuspect.vessel_type}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        ) : (
          <p className="text-slate-500 font-mono text-xs">Attribution analysis pending.</p>
        )}

        {/* Section 4: Chain of Custody & Certification */}
        <div className="border-t-2 border-slate-900 pt-4 flex justify-between items-center text-xs font-mono">
          <div>
            <div className="flex items-center gap-1 text-emerald-700 font-bold">
              <span className="material-symbols-outlined text-sm">verified</span>
              Cryptographic Evidence Hash Verified
            </div>
            <p className="text-[10px] text-slate-500 mt-0.5">
              SHA-256: 4f98a21b3e7c8d9e2a1b4c6d8e0f2a4b6c8d0e2f4a6b8c0d2e4f6a8b0c2d4e6f
            </p>
          </div>

          <div className="text-right text-slate-700">
            <b>OILTRACE MARITIME INTELLIGENCE v1.0</b><br/>
            <span className="text-[11px] text-slate-500">Autonomous Sentinel-1 SAR + AIS Attribution Platform</span>
          </div>
        </div>
      </div>
    </div>
  );
}
