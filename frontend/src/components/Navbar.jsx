import React from 'react';
import { 
  Radar, 
  Satellite, 
  Waves, 
  Ship, 
  FileText, 
  ShieldCheck, 
  Play, 
  Sparkles,
  Layers
} from 'lucide-react';

export default function Navbar({ 
  cases = [], 
  selectedCaseId, 
  onSelectCase, 
  activeTab, 
  setActiveTab,
  onAutoRunPipeline,
  isRunningPipeline,
  pipelineStatus
}) {
  const tabs = [
    { id: 'preflight', label: '1. Ingestion & Validator', icon: ShieldCheck },
    { id: 'detection', label: '2. SAR Detection Studio', icon: Satellite },
    { id: 'drift', label: '3. Lagrangian Drift Modeling', icon: Waves },
    { id: 'attribution', label: '4. AIS Vessel Attribution', icon: Ship },
    { id: 'dossier', label: '5. Forensic Dossier Export', icon: FileText },
  ];

  return (
    <header className="top-navbar">
      <div className="brand-section">
        <div className="brand-icon">
          <Radar size={24} color="#ffffff" />
        </div>
        <div>
          <h1 className="brand-title">AEGIS MARITIME</h1>
          <p className="brand-subtitle">SAR Spill Detection & AIS Attribution Intelligence</p>
        </div>
      </div>

      <nav className="nav-tabs-container">
        {tabs.map((t) => {
          const Icon = t.icon;
          const isActive = activeTab === t.id;
          return (
            <button
              key={t.id}
              className={`nav-tab-btn ${isActive ? 'active' : ''}`}
              onClick={() => setActiveTab(t.id)}
            >
              <Icon size={16} />
              <span>{t.label}</span>
            </button>
          );
        })}
      </nav>

      <div className="nav-case-selector">
        <select 
          className="case-select-dropdown"
          value={selectedCaseId}
          onChange={(e) => onSelectCase(e.target.value)}
        >
          {cases.map((c) => (
            <option key={c.case_id} value={c.case_id}>
              {c.case_id} ({c.name || 'Offshore Incident'})
            </option>
          ))}
        </select>

        <button 
          className="btn btn-cyan"
          onClick={onAutoRunPipeline}
          disabled={isRunningPipeline}
          title="Executes Module 0 -> Module A -> Module B -> Module C in sequence"
        >
          {isRunningPipeline ? (
            <>
              <div className="radar-pulse-container" style={{ width: 14, height: 14 }}>
                <div className="radar-dot" style={{ background: '#04101c' }}></div>
                <div className="radar-ring" style={{ borderColor: '#04101c' }}></div>
              </div>
              <span>Processing Case...</span>
            </>
          ) : (
            <>
              <Sparkles size={16} />
              <span>Auto-Run Pipeline</span>
            </>
          )}
        </button>
      </div>
    </header>
  );
}
