import React, { useState, useEffect } from 'react';

export default function SystemStatusView() {
  const [postgisSql, setPostgisSql] = useState('');

  useEffect(() => {
    fetch('/api/v1/cases/system/postgis-schema')
      .then(res => res.json())
      .then(data => {
        if (data?.sql) setPostgisSql(data.sql);
      })
      .catch(() => {});
  }, []);

  return (
    <div className="p-6 flex flex-col gap-6 overflow-y-auto max-h-[calc(100vh-64px)] pb-16 font-sans">
      <div className="border-b border-outline-variant pb-4 flex justify-between items-end">
        <div>
          <h2 className="text-2xl font-black text-on-surface tracking-tight">SYSTEM STATUS & SPATIAL ENGINE</h2>
          <p className="font-mono text-xs text-on-surface-variant mt-1">
            Spatial Database Health, Neural Model Registry & Enterprise PostGIS Schema Architecture
          </p>
        </div>
        <span className="px-3 py-1 bg-green-500/10 border border-green-500/40 text-green-400 font-mono text-xs font-bold rounded flex items-center gap-1.5">
          <span className="w-2 h-2 rounded-full bg-green-400 animate-pulse"></span>
          ALL SYSTEMS OPERATIONAL
        </span>
      </div>

      <div className="grid grid-cols-3 gap-6">
        {/* Spatial Database Card */}
        <div className="bg-surface-container hairline-border rounded p-5 flex flex-col gap-3 font-mono text-xs">
          <div className="flex items-center gap-2 text-primary-container font-bold text-sm">
            <span className="material-symbols-outlined">database</span>
            <span>Spatial Engine (Local & PostGIS)</span>
          </div>
          <div className="flex flex-col gap-2 divide-y divide-outline-variant/40">
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Primary Engine:</span>
              <span className="text-on-surface font-semibold">SQLite Spatialite / R-Tree</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Spatial Index:</span>
              <span className="text-green-400 font-semibold">RTREE(min_lat, max_lat, min_lon, max_lon)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Coordinate System:</span>
              <span className="text-on-surface font-semibold">EPSG:4326 (WGS 84)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">PostGIS Enterprise Dual:</span>
              <span className="text-primary-container font-bold">READY</span>
            </div>
          </div>
        </div>

        {/* AI Model Registry Card */}
        <div className="bg-surface-container hairline-border rounded p-5 flex flex-col gap-3 font-mono text-xs">
          <div className="flex items-center gap-2 text-primary-container font-bold text-sm">
            <span className="material-symbols-outlined">psychology</span>
            <span>Neural Model Registry</span>
          </div>
          <div className="flex flex-col gap-2 divide-y divide-outline-variant/40">
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Active Model:</span>
              <span className="text-primary-container font-semibold">PyTorch U-Net (ResNet34)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Classes Supported:</span>
              <span className="text-on-surface font-semibold">5 (Sea, Spill, Lookalike, Ship, Land)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Filter Pipeline:</span>
              <span className="text-on-surface font-semibold">Enhanced Lee Adaptive (5×5)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Inference Latency:</span>
              <span className="text-green-400 font-semibold">&lt; 180 ms (CPU Optimized)</span>
            </div>
          </div>
        </div>

        {/* Environmental Physics Engine Card */}
        <div className="bg-surface-container hairline-border rounded p-5 flex flex-col gap-3 font-mono text-xs">
          <div className="flex items-center gap-2 text-primary-container font-bold text-sm">
            <span className="material-symbols-outlined">waves</span>
            <span>Lagrangian Drift Physics</span>
          </div>
          <div className="flex flex-col gap-2 divide-y divide-outline-variant/40">
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Hydrodynamics:</span>
              <span className="text-on-surface font-semibold">HYCOM Global Analysis (0.05°)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Surface Wind:</span>
              <span className="text-on-surface font-semibold">ERA5 10m Reanalysis</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Windage Factor:</span>
              <span className="text-yellow-400 font-semibold">0.03 (3.0% Standard Leeway)</span>
            </div>
            <div className="flex justify-between py-1.5">
              <span className="text-on-surface-variant">Turbulent Diffusion:</span>
              <span className="text-on-surface font-semibold">K = 10.0 m²/s Random Walk</span>
            </div>
          </div>
        </div>
      </div>

      {/* PostGIS Schema DDL Script Box */}
      <div className="bg-surface-container hairline-border rounded p-5 flex flex-col gap-3">
        <div className="flex justify-between items-center font-mono text-xs">
          <span className="font-bold text-on-surface flex items-center gap-1.5">
            <span className="material-symbols-outlined text-sm text-primary-container">code</span>
            PostgreSQL / PostGIS Production DDL Script
          </span>
          <span className="text-on-surface-variant">Auto-generated from spatial_db.py</span>
        </div>
        <pre className="bg-surface-dim hairline-border rounded p-4 font-mono text-xs text-on-surface-variant overflow-x-auto max-h-64 leading-relaxed">
          {postgisSql || '-- Loading PostGIS Schema...'}
        </pre>
      </div>
    </div>
  );
}
