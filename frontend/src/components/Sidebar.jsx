import React from 'react';

export default function Sidebar({ 
  activeTab, 
  setActiveTab, 
  caseId,
  isBackendConnected = true 
}) {
  const navItems = [
    { id: 'dashboard', label: 'Dashboard', icon: 'dashboard' },
    { id: 'workspace', label: 'Investigation Workspace', icon: 'folder_open' },
    { id: 'detection', label: 'SAR Detection', icon: 'radar' },
    { id: 'drift', label: 'Drift Analysis', icon: 'water' },
    { id: 'attribution', label: 'AIS Attribution', icon: 'directions_boat' },
    { id: 'dossier', label: 'Investigation Dossier', icon: 'description' },
    { id: 'system', label: 'System Status', icon: 'dns' }
  ];

  return (
    <aside className="bg-surface flex flex-col h-screen fixed left-0 top-0 z-40 w-[320px] border-r border-outline-variant select-none">
      {/* Brand Header */}
      <div className="p-4 border-b border-outline-variant flex items-center gap-3">
        <div className="w-10 h-10 rounded border border-primary-container/40 overflow-hidden shrink-0 flex items-center justify-center bg-surface-container-high shadow-[0_0_15px_rgba(0,229,255,0.2)]">
          <span className="material-symbols-outlined text-primary-container text-2xl">radar</span>
        </div>
        <div>
          <h1 className="font-sans text-xl font-black text-primary-container tracking-tighter">OILTRACE</h1>
          <p className="font-mono text-[10px] text-on-surface-variant tracking-[0.18em] uppercase">Maritime Intelligence</p>
        </div>
      </div>

      {/* New Investigation CTA */}
      <div className="p-4">
        <button 
          onClick={() => setActiveTab('workspace')}
          className="w-full h-10 bg-primary-container text-[#051424] font-sans text-sm font-bold flex items-center justify-center gap-2 hover:bg-primary-fixed transition-colors shadow-[0_2px_10px_rgba(0,229,255,0.25)] rounded-sm cursor-pointer"
        >
          <span className="material-symbols-outlined text-lg font-bold">add</span>
          Active Investigation
        </button>
      </div>

      {/* Navigation Items */}
      <nav className="flex-1 overflow-y-auto py-2 flex flex-col gap-1 px-2 font-sans text-sm">
        {navItems.map((item) => {
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`flex items-center gap-3 px-3 py-2.5 rounded-sm transition-all duration-150 text-left cursor-pointer ${
                isActive
                  ? 'text-primary-container border-l-2 border-primary-container bg-surface-container-high font-semibold shadow-[inset_0_0_12px_rgba(0,229,255,0.08)]'
                  : 'text-on-surface-variant hover:text-on-surface hover:bg-surface-variant border-l-2 border-transparent'
              }`}
            >
              <span className={`material-symbols-outlined text-lg ${isActive ? 'text-primary-container' : ''}`}>
                {item.icon}
              </span>
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>

      {/* Footer Status Indicators */}
      <div className="mt-auto border-t border-outline-variant p-3 flex flex-col gap-2 font-mono text-xs">
        <div className="flex items-center justify-between text-on-surface-variant px-2 py-1 bg-surface-container-lowest/50 rounded">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-sm">pending_actions</span>
            <span className="text-[11px] uppercase tracking-wider">Case: {caseId ? caseId.split('_')[0] : 'CASE-001'}</span>
          </div>
          <span className="w-2 h-2 rounded-full bg-primary-container animate-pulse"></span>
        </div>
        <div className="flex items-center justify-between text-on-surface-variant px-2 py-1 bg-surface-container-lowest/50 rounded">
          <div className="flex items-center gap-2">
            <span className="material-symbols-outlined text-sm text-green-400">sensors</span>
            <span className="text-[11px] uppercase tracking-wider">FastAPI Backend</span>
          </div>
          <span className="text-[10px] text-green-400 font-bold">ONLINE</span>
        </div>
      </div>
    </aside>
  );
}
