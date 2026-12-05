import React from 'react';

export default function TopHeader({
  cases = [],
  selectedCaseId,
  onSelectCase,
  isRunningPipeline,
  onAutoRunPipeline,
  activeTabTitle
}) {
  return (
    <header className="flex justify-between items-center w-[calc(100%-320px)] h-16 px-6 ml-[320px] fixed top-0 right-0 z-30 bg-surface-container border-b border-outline-variant select-none">
      {/* Left: Case Selector & Breadcrumb */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <span className="material-symbols-outlined text-primary-container text-lg">folder</span>
          <select
            value={selectedCaseId}
            onChange={(e) => onSelectCase(e.target.value)}
            className="bg-surface-container-highest border border-outline-variant text-on-surface font-mono text-xs px-3 py-1.5 rounded focus:outline-none focus:border-primary-container cursor-pointer"
          >
            {cases.map((c) => (
              <option key={c.case_id} value={c.case_id}>
                {c.case_id} — {c.name || 'Offshore Incident'}
              </option>
            ))}
          </select>
        </div>

        {activeTabTitle && (
          <div className="flex items-center gap-2 border-l border-outline-variant pl-4 text-xs font-mono text-on-surface-variant">
            <span>MODULE:</span>
            <span className="text-primary-container font-semibold uppercase">{activeTabTitle}</span>
          </div>
        )}
      </div>

      {/* Right: Pipeline Actions & System Indicators */}
      <div className="flex items-center gap-4">
        {/* Auto-Run Full Pipeline Button */}
        <button
          onClick={onAutoRunPipeline}
          disabled={isRunningPipeline}
          className="flex items-center gap-2 px-3.5 py-1.5 bg-primary-container/10 border border-primary-container text-primary-container hover:bg-primary-container hover:text-[#051424] font-sans text-xs font-bold rounded transition-all shadow-[0_0_12px_rgba(0,229,255,0.15)] disabled:opacity-50 cursor-pointer"
        >
          {isRunningPipeline ? (
            <>
              <span className="w-2 h-2 rounded-full bg-primary-container animate-ping"></span>
              <span>Running Investigation...</span>
            </>
          ) : (
            <>
              <span className="material-symbols-outlined text-sm">auto_mode</span>
              <span>Auto-Run Full Pipeline</span>
            </>
          )}
        </button>

        {/* Active Status Badge */}
        <div className="flex items-center gap-2 px-3 py-1 bg-surface-variant rounded border border-outline-variant text-xs font-mono">
          <span className="w-2 h-2 rounded-full bg-primary-container animate-pulse"></span>
          <span className="text-primary-container uppercase font-semibold">Active Watch</span>
        </div>

        {/* Quick Action Icons */}
        <div className="flex items-center gap-1 text-on-surface-variant border-l border-outline-variant pl-3">
          <button className="w-8 h-8 flex items-center justify-center hover:text-primary-container hover:bg-surface-variant rounded transition-colors cursor-pointer">
            <span className="material-symbols-outlined text-lg">notifications</span>
          </button>
          <button className="w-8 h-8 flex items-center justify-center hover:text-primary-container hover:bg-surface-variant rounded transition-colors cursor-pointer">
            <span className="material-symbols-outlined text-lg">tune</span>
          </button>
          <button className="w-8 h-8 flex items-center justify-center hover:text-primary-container hover:bg-surface-variant rounded transition-colors cursor-pointer">
            <span className="material-symbols-outlined text-lg">help</span>
          </button>
        </div>

        {/* Analyst Avatar */}
        <div className="w-8 h-8 rounded-full bg-surface-variant border border-primary-container/40 flex items-center justify-center overflow-hidden">
          <span className="material-symbols-outlined text-primary-container text-lg">person</span>
        </div>
      </div>
    </header>
  );
}
