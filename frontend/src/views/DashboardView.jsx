import React from 'react';

export default function DashboardView({
  cases = [],
  selectedCaseId,
  onSelectCase,
  onOpenWorkspace,
  detectionData,
  suspects = [],
  aisTracks = null,
  report = null
}) {
  const primarySlick = detectionData?.summary?.primary_slick;
  const primarySuspect = suspects[0] || null;
  const vesselCount = aisTracks?.features?.length ?? 0;
  const timelineEvents = report?.forensic_timeline_events || [];

  return (
    <div className="p-6 flex flex-col gap-6 overflow-y-auto max-h-[calc(100vh-64px)] pb-16">
      {/* Top Title & Briefing */}
      <div className="flex justify-between items-end border-b border-outline-variant pb-4">
        <div>
          <h2 className="font-sans text-2xl font-black text-on-surface tracking-tight">
            MARITIME DISASTER & VESSEL ATTRIBUTION DASHBOARD
          </h2>
          <p className="font-mono text-xs text-on-surface-variant mt-1">
            Real-Time Sentinel-1 SAR Radar Analysis & Spatio-Temporal AIS Tracking Feed
          </p>
        </div>
        <div className="flex items-center gap-3">
          <span className="font-mono text-xs text-on-surface-variant">Surveillance Grid:</span>
          <span className="px-2.5 py-1 bg-surface-container-high border border-outline-variant text-primary-container font-mono text-xs rounded">
            INDIAN OCEAN // MALACCA // PERSIAN GULF
          </span>
        </div>
      </div>

      {/* 4 Metric KPI Cards */}
      <div className="grid grid-cols-4 gap-4">
        {/* Metric 1 */}
        <div className="bg-surface-container hairline-border p-4 rounded-sm flex flex-col justify-between relative overflow-hidden">
          <div className="flex justify-between items-start">
            <span className="font-mono text-[11px] text-on-surface-variant uppercase tracking-wider">Active Investigations</span>
            <span className="material-symbols-outlined text-primary-container text-xl">travel_explore</span>
          </div>
          <div className="my-2">
            <span className="font-sans text-3xl font-black text-primary-container">{cases.length || 3}</span>
            <span className="font-mono text-xs text-on-surface-variant ml-2">Cases Loaded</span>
          </div>
          <div className="font-mono text-[11px] text-green-400 flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">check_circle</span>
            <span>All spatial grids synchronized</span>
          </div>
        </div>

        {/* Metric 2 */}
        <div className="bg-surface-container hairline-border p-4 rounded-sm flex flex-col justify-between relative overflow-hidden">
          <div className="flex justify-between items-start">
            <span className="font-mono text-[11px] text-on-surface-variant uppercase tracking-wider">Observed Slick Area</span>
            <span className="material-symbols-outlined text-error text-xl">waves</span>
          </div>
          <div className="my-2">
            <span className="font-sans text-3xl font-black text-error">
              {primarySlick?.area_sqkm != null ? primarySlick.area_sqkm.toFixed(2) : '—'}
            </span>
            <span className="font-mono text-xs text-on-surface-variant ml-1">km²</span>
          </div>
          <div className="font-mono text-[11px] text-on-surface-variant flex items-center gap-1">
            <span className="text-error font-semibold">
              {primarySlick?.perimeter_km != null ? `${primarySlick.perimeter_km.toFixed(1)} km` : 'Pending'}
            </span>
            <span>
              • Elong: {primarySlick?.elongation != null ? `${primarySlick.elongation.toFixed(2)}×` : '—'}
            </span>
          </div>
        </div>

        {/* Metric 3 */}
        <div className="bg-surface-container hairline-border p-4 rounded-sm flex flex-col justify-between relative overflow-hidden">
          <div className="flex justify-between items-start">
            <span className="font-mono text-[11px] text-on-surface-variant uppercase tracking-wider">AIS Monitored Vessels</span>
            <span className="material-symbols-outlined text-primary text-xl">directions_boat</span>
          </div>
          <div className="my-2">
            <span className="font-sans text-3xl font-black text-on-surface">{vesselCount}</span>
            <span className="font-mono text-xs text-on-surface-variant ml-2">Transiting AOI</span>
          </div>
          <div className="font-mono text-[11px] text-primary-container flex items-center gap-1">
            <span className="material-symbols-outlined text-sm">hub</span>
            <span>SQLite Spatial R-Tree indexed</span>
          </div>
        </div>

        {/* Metric 4 */}
        <div className="bg-surface-container hairline-border p-4 rounded-sm flex flex-col justify-between relative overflow-hidden">
          <div className="flex justify-between items-start">
            <span className="font-mono text-[11px] text-on-surface-variant uppercase tracking-wider">Attribution Confidence</span>
            <span className="material-symbols-outlined text-primary-container text-xl">gavel</span>
          </div>
          <div className="my-2">
            <span className="font-sans text-3xl font-black text-primary-container">
              {primarySuspect?.composite_score != null ? `${primarySuspect.composite_score.toFixed(1)}%` : '—'}
            </span>
          </div>
          <div className="font-mono text-[11px] text-error flex items-center gap-1 font-bold">
            <span className="w-1.5 h-1.5 rounded-full bg-error animate-ping"></span>
            <span>{primarySuspect?.verdict || 'AWAITING ATTRIBUTION'}</span>
          </div>
        </div>
      </div>

      {/* Main Row: Cases Table (Left) + Satellite Alerts Feed (Right) */}
      <div className="grid grid-cols-3 gap-6">
        {/* Cases Table - 2 Columns */}
        <div className="col-span-2 bg-surface-container hairline-border rounded-sm p-5 flex flex-col gap-4">
          <div className="flex justify-between items-center border-b border-outline-variant pb-3">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-primary-container">table_chart</span>
              <h3 className="font-sans text-base font-bold text-on-surface">Active Incident Investigations</h3>
            </div>
            <span className="font-mono text-xs text-on-surface-variant">Select case to launch workspace</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left font-sans text-xs">
              <thead className="border-b border-outline-variant bg-surface-container-lowest text-on-surface-variant font-mono text-[11px] uppercase tracking-wider">
                <tr>
                  <th className="py-2.5 px-3">Case ID</th>
                  <th className="py-2.5 px-3">Incident Name</th>
                  <th className="py-2.5 px-3">Region</th>
                  <th className="py-2.5 px-3">Target Time</th>
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3 text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-outline-variant/40">
                {cases.map((c) => {
                  const isSelected = c.case_id === selectedCaseId;
                  return (
                    <tr
                      key={c.case_id}
                      onClick={() => onSelectCase(c.case_id)}
                      className={`hover:bg-surface-variant/70 transition-colors cursor-pointer ${
                        isSelected ? 'bg-primary-container/5 border-l-2 border-primary-container' : ''
                      }`}
                    >
                      <td className="py-3 px-3 font-mono font-bold text-primary-container">{c.case_id.split('_')[0]}</td>
                      <td className="py-3 px-3 font-semibold text-on-surface">{c.name}</td>
                      <td className="py-3 px-3 font-mono text-on-surface-variant">{c.region || 'Offshore'}</td>
                      <td className="py-3 px-3 font-mono text-on-surface-variant">{c.target_timestamp || '—'}</td>
                      <td className="py-3 px-3">
                        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase bg-error/20 text-error border border-error/40">
                          {c.status || 'ACTIVE'}
                        </span>
                      </td>
                      <td className="py-3 px-3 text-right">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            onSelectCase(c.case_id);
                            onOpenWorkspace();
                          }}
                          className="px-3 py-1 bg-primary-container text-[#051424] hover:bg-primary font-mono text-xs font-bold rounded transition-all cursor-pointer"
                        >
                          OPEN
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Satellite Alerts Feed - 1 Column */}
        <div className="bg-surface-container hairline-border rounded-sm p-5 flex flex-col gap-4">
          <div className="flex justify-between items-center border-b border-outline-variant pb-3">
            <div className="flex items-center gap-2">
              <span className="material-symbols-outlined text-primary-container">sensors</span>
              <h3 className="font-sans text-base font-bold text-on-surface">Real-Time Alerts</h3>
            </div>
            <span className="font-mono text-[10px] text-primary-container animate-pulse uppercase">LIVE STREAM</span>
          </div>

          <div className="flex flex-col gap-3 font-mono text-xs">
            {timelineEvents.length > 0 ? (
              timelineEvents.map((ev, idx) => (
                <div key={idx} className="p-3 bg-surface-dim hairline-border rounded flex flex-col gap-1 border-l-2 border-l-primary-container">
                  <div className="flex justify-between text-[11px]">
                    <span className="text-primary-container font-bold uppercase">{ev.stage}</span>
                    <span className="text-on-surface-variant">{ev.status}</span>
                  </div>
                  <p className="text-on-surface text-[11px] font-sans">{ev.description}</p>
                </div>
              ))
            ) : (
              <div className="p-4 bg-surface-dim hairline-border rounded text-on-surface-variant text-center text-[11px]">
                Run the investigation pipeline on the selected case to populate forensic timeline events.
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
