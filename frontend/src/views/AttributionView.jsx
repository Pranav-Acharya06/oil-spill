import React, { useState } from 'react';
import FoliumMap from '../components/FoliumMap';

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
  onNavigateToTab,
  onSelectVessel,
  selectedVesselMmsi
}) {
  const activeMmsi = selectedVesselMmsi || primarySuspect?.mmsi || suspects[0]?.mmsi || null;

  // Attribution factor weights
  const [weightProx, setWeightProx] = useState(0.35);
  const [weightAlign, setWeightAlign] = useState(0.20);
  const [weightSpeed, setWeightSpeed] = useState(0.20);
  const [weightGap, setWeightGap] = useState(0.15);
  const [weightType, setWeightType] = useState(0.10);

  const bbox = caseData?.bbox || [18.7, 72.2, 19.3, 72.85];
  const centerLat = originWindow?.origin_centroid?.latitude || (bbox[0] + bbox[2]) / 2;
  const centerLon = originWindow?.origin_centroid?.longitude || (bbox[1] + bbox[3]) / 2;

  const currentSuspect = suspects.find(s => s.mmsi === activeMmsi) || suspects[0] || null;
  const getFactorScore = (suspect, key) => {
    const val = suspect?.scorecard?.[key]?.score ?? suspect?.score_breakdown?.[key];
    return typeof val === 'number' ? val : 0;
  };

  const handleApplyWeights = () => {
    onRunAttribution({
      weight_proximity: weightProx,
      weight_alignment: weightAlign,
      weight_speed_anomaly: weightSpeed,
      weight_ais_gap: weightGap,
      weight_vessel_type: weightType
    });
  };

  const getVerdictChip = (verdict, score) => {
    if (verdict === 'PRIMARY SUSPECT' || score >= 80) {
      return (
        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase bg-error/20 text-error border border-error/50 shadow-[0_0_8px_rgba(244,63,94,0.3)]">
          PRIMARY SUSPECT
        </span>
      );
    }
    if (verdict === 'HIGH SUSPICION' || score >= 60) {
      return (
        <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase bg-yellow-500/20 text-yellow-400 border border-yellow-500/50">
          HIGH SUSPICION
        </span>
      );
    }
    return (
      <span className="px-2 py-0.5 rounded text-[10px] font-mono font-bold uppercase bg-surface-variant text-on-surface-variant border border-outline-variant">
        CLEARED
      </span>
    );
  };

  return (
    <div className="flex h-[calc(100vh-64px)] w-full overflow-hidden bg-background">
      {/* Center Panel: Map with Estimated Origin & AIS Tracks */}
      <section className="flex-1 bg-surface-container hairline-border m-2 mr-1 rounded overflow-hidden flex flex-col relative">
        <div className="w-full h-full">
          <FoliumMap
            caseId={caseId}
            showSpill={true}
            showOrigin={true}
            showParticles={false}
            showAis={true}
            selectedVesselMmsi={activeMmsi}
            height="100%"
          />
        </div>

        {/* Floating Map Legend */}
        <div className="absolute top-4 left-4 z-20 bg-surface-container/90 backdrop-blur-md hairline-border p-3 rounded flex flex-col gap-1.5 text-xs font-mono">
          <span className="text-[10px] text-on-surface-variant uppercase font-bold">Attribution Map Overlay</span>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-[#00e5ff]"></span>
            <span className="text-on-surface">Release Origin Envelope</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-error"></span>
            <span className="text-error font-semibold">Selected Suspect Voyage</span>
          </div>
          <div className="flex items-center gap-2">
            <span className="w-3 h-1 bg-yellow-400"></span>
            <span className="text-yellow-400">Speed Drop / Loitering</span>
          </div>
        </div>

        {/* Action Trigger Re-Score Bar */}
        <div className="absolute bottom-4 left-4 z-20">
          <button
            onClick={handleApplyWeights}
            disabled={isAttributing}
            className="px-4 py-2 bg-primary-container text-[#051424] font-sans text-xs font-bold rounded flex items-center gap-2 shadow-[0_4px_15px_rgba(0,229,255,0.3)] hover:bg-primary transition-all cursor-pointer"
          >
            <span className="material-symbols-outlined text-base">gavel</span>
            <span>{isAttributing ? 'Computing Attribution Scores...' : 'Re-Run Multi-Factor Attribution'}</span>
          </button>
        </div>
      </section>

      {/* Right Panel: Ranked Suspect Leaderboard & Deep Scorecard */}
      <aside className="w-[440px] bg-surface-container hairline-border m-2 ml-1 rounded overflow-y-auto flex flex-col gap-5 p-5">
        <div>
          <h2 className="font-sans text-xl font-bold text-on-surface">AIS Vessel Attribution</h2>
          <span className="font-mono text-[10px] text-primary-container uppercase tracking-widest mt-0.5 block font-bold">
            MODULE C — FORENSIC SCORECARD
          </span>
        </div>

        {/* Suspects Table */}
        <div className="flex flex-col gap-2 p-3 bg-surface-dim hairline-border rounded">
          <div className="flex justify-between items-center text-xs font-mono">
            <span className="text-on-surface font-bold uppercase">Ranked Suspects ({suspects.length})</span>
            <span className="text-[10px] text-primary-container">Click to inspect</span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left font-mono text-[11px]">
              <thead className="border-b border-outline-variant text-on-surface-variant uppercase text-[10px]">
                <tr>
                  <th className="py-1 px-1.5">Rk</th>
                  <th className="py-1 px-1.5">Vessel Name</th>
                  <th className="py-1 px-1.5">Score</th>
                  <th className="py-1 px-1.5 text-right">Verdict</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-outline-variant/30">
                {suspects.map((s) => {
                  const isSelected = s.mmsi === activeMmsi;
                  return (
                    <tr
                      key={s.mmsi}
                      onClick={() => {
                        if (onSelectVessel) onSelectVessel(s.mmsi);
                      }}
                      className={`hover:bg-surface-variant cursor-pointer transition-colors ${
                        isSelected ? 'bg-primary-container/10 border-l-2 border-primary-container' : ''
                      }`}
                    >
                      <td className="py-2 px-1.5 font-bold text-primary-container">#{s.rank || 1}</td>
                      <td className="py-2 px-1.5 text-on-surface font-semibold truncate max-w-[130px]">
                        {s.vessel_name}
                      </td>
                      <td className="py-2 px-1.5 font-bold font-sans">
                        <span className={s.composite_score >= 80 ? 'text-error' : 'text-primary-container'}>
                          {s.composite_score?.toFixed(1)}%
                        </span>
                      </td>
                      <td className="py-2 px-1.5 text-right">
                        {getVerdictChip(s.verdict, s.composite_score)}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>

        {/* Selected Suspect Deep Forensic Breakdown */}
        {currentSuspect && (
          <div className="flex flex-col gap-3 p-4 bg-surface-dim hairline-border rounded border-l-2 border-l-error">
            <div className="flex justify-between items-start">
              <div>
                <span className="font-mono text-[10px] text-error font-bold uppercase tracking-wider block">
                  Rank #{currentSuspect.rank || 1} Suspect
                </span>
                <h3 className="font-sans text-lg font-black text-on-surface mt-0.5">
                  {currentSuspect.vessel_name}
                </h3>
                <span className="font-mono text-xs text-on-surface-variant">
                  MMSI: {currentSuspect.mmsi} • Type: {currentSuspect.vessel_type}
                </span>
              </div>
              <div className="text-right">
                <span className="font-sans text-2xl font-black text-error">
                  {currentSuspect.composite_score?.toFixed(1)}%
                </span>
                <span className="font-mono text-[9px] text-on-surface-variant block uppercase">CONFIDENCE</span>
              </div>
            </div>

            {/* 5-Factor Progress Bars */}
            <div className="flex flex-col gap-2 pt-2 border-t border-outline-variant font-mono text-[11px]">
              {/* Factor 1 */}
              <div>
                <div className="flex justify-between text-[10px]">
                  <span className="text-on-surface">1. Origin Proximity (35%)</span>
                  <span className="text-primary-container font-bold">{getFactorScore(currentSuspect, 'proximity').toFixed(1)}%</span>
                </div>
                <div className="w-full h-1.5 bg-surface-container rounded overflow-hidden mt-1">
                  <div
                    className="h-full bg-primary-container rounded"
                    style={{ width: `${getFactorScore(currentSuspect, 'proximity')}%` }}
                  ></div>
                </div>
              </div>

              {/* Factor 2 */}
              <div>
                <div className="flex justify-between text-[10px]">
                  <span className="text-on-surface">2. Trajectory Alignment (20%)</span>
                  <span className="text-purple-400 font-bold">{getFactorScore(currentSuspect, 'alignment').toFixed(1)}%</span>
                </div>
                <div className="w-full h-1.5 bg-surface-container rounded overflow-hidden mt-1">
                  <div
                    className="h-full bg-purple-400 rounded"
                    style={{ width: `${getFactorScore(currentSuspect, 'alignment')}%` }}
                  ></div>
                </div>
              </div>

              {/* Factor 3 */}
              <div>
                <div className="flex justify-between text-[10px]">
                  <span className="text-on-surface">3. Speed Drop / Loitering (20%)</span>
                  <span className="text-yellow-400 font-bold">{getFactorScore(currentSuspect, 'speed_anomaly').toFixed(1)}%</span>
                </div>
                <div className="w-full h-1.5 bg-surface-container rounded overflow-hidden mt-1">
                  <div
                    className="h-full bg-yellow-400 rounded"
                    style={{ width: `${getFactorScore(currentSuspect, 'speed_anomaly')}%` }}
                  ></div>
                </div>
              </div>

              {/* Factor 4 */}
              <div>
                <div className="flex justify-between text-[10px]">
                  <span className="text-on-surface">4. Dark AIS Transponder Silence (15%)</span>
                  <span className="text-error font-bold">{getFactorScore(currentSuspect, 'ais_gap').toFixed(1)}%</span>
                </div>
                <div className="w-full h-1.5 bg-surface-container rounded overflow-hidden mt-1">
                  <div
                    className="h-full bg-error rounded"
                    style={{ width: `${getFactorScore(currentSuspect, 'ais_gap')}%` }}
                  ></div>
                </div>
              </div>

              {/* Factor 5 */}
              <div>
                <div className="flex justify-between text-[10px]">
                  <span className="text-on-surface">5. Vessel Type Plausibility (10%)</span>
                  <span className="text-green-400 font-bold">{getFactorScore(currentSuspect, 'vessel_type').toFixed(1)}%</span>
                </div>
                <div className="w-full h-1.5 bg-surface-container rounded overflow-hidden mt-1">
                  <div
                    className="h-full bg-green-400 rounded"
                    style={{ width: `${getFactorScore(currentSuspect, 'vessel_type')}%` }}
                  ></div>
                </div>
              </div>
            </div>

            {/* Dossier Action CTA */}
            <button
              onClick={() => onNavigateToTab('dossier')}
              className="mt-2 w-full py-2 bg-surface-container hover:bg-surface-variant border border-outline-variant text-primary-container font-mono text-xs font-bold rounded flex items-center justify-center gap-1.5 transition-colors cursor-pointer"
            >
              <span className="material-symbols-outlined text-sm">description</span>
              <span>Generate Prosecution Dossier</span>
            </button>
          </div>
        )}
      </aside>
    </div>
  );
}
