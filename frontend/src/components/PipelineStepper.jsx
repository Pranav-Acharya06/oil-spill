import React from 'react';
import { CheckCircle2, Circle, Clock, AlertTriangle } from 'lucide-react';

export default function PipelineStepper({ status, activeTab, setActiveTab }) {
  const steps = [
    { id: 'preflight', name: 'M0: Data Ingestion & Validator', key: 'validated' },
    { id: 'detection', name: 'MA: SAR Detection & Polygons', key: 'detected' },
    { id: 'drift', name: 'MB: Lagrangian Hindcast & Forecast', key: 'drift_computed' },
    { id: 'attribution', name: 'MC: AIS Vessel Attribution', key: 'attributed' },
    { id: 'dossier', name: 'MD: Forensic Legal Dossier', key: 'report_ready' },
  ];

  return (
    <div className="pipeline-stepper-bar">
      <div className="stepper-steps">
        <span style={{ color: 'var(--text-muted)', fontSize: '0.72rem', textTransform: 'uppercase', fontFamily: 'var(--font-mono)' }}>
          Pipeline State:
        </span>
        {steps.map((step, idx) => {
          const isDone = status[step.key];
          const isCurrent = activeTab === step.id;
          return (
            <div 
              key={step.id} 
              className={`step-item ${isCurrent ? 'active' : ''} ${isDone ? 'completed' : ''}`}
              style={{ cursor: 'pointer' }}
              onClick={() => setActiveTab(step.id)}
            >
              {isDone ? (
                <CheckCircle2 size={14} color="#10b981" />
              ) : (
                <span className="step-dot" />
              )}
              <span>{step.name}</span>
              {idx < steps.length - 1 && <span style={{ color: 'rgba(255,255,255,0.1)', marginLeft: 8 }}>›</span>}
            </div>
          );
        })}
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <span className="badge badge-cyan">
          Spatial Engine: Spatialite R-Tree Active
        </span>
        <span className="badge badge-purple">
          Model: U-Net SAR v1.0
        </span>
      </div>
    </div>
  );
}
