const BASE_URL = '/api/v1';

export const api = {
  // Module 0 - Cases & Data
  async listCases() {
    const res = await fetch(`${BASE_URL}/cases`);
    if (!res.ok) throw new Error(`Failed to list cases: ${res.statusText}`);
    return res.json();
  },

  async getCase(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}`);
    if (!res.ok) throw new Error(`Failed to get case ${caseId}: ${res.statusText}`);
    return res.json();
  },

  async validateCase(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}/validate`, {
      method: 'POST'
    });
    if (!res.ok) throw new Error(`Validation failed for ${caseId}: ${res.statusText}`);
    return res.json();
  },

  async getAisTracks(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}/ais/tracks`);
    if (!res.ok) return null;
    return res.json();
  },

  async getAisPositions(caseId, params = {}) {
    const query = new URLSearchParams(params).toString();
    const res = await fetch(`${BASE_URL}/cases/${caseId}/ais/positions${query ? `?${query}` : ''}`);
    if (!res.ok) return [];
    return res.json();
  },

  async getOceanCurrents(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}/environmental/currents`);
    if (!res.ok) return null;
    return res.json();
  },

  async getWindVectors(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}/environmental/wind`);
    if (!res.ok) return null;
    return res.json();
  },

  async getSarMetadata(caseId) {
    const res = await fetch(`${BASE_URL}/cases/${caseId}/sar/metadata`);
    if (!res.ok) return null;
    return res.json();
  },

  getSarPreviewUrl(caseId) {
    return `${BASE_URL}/cases/${caseId}/sar/preview`;
  },

  // Module A - Detection
  async listModels() {
    const res = await fetch(`${BASE_URL}/detection/models`);
    if (!res.ok) throw new Error('Failed to list models');
    return res.json();
  },

  async runDetection(caseId, options = {}) {
    const res = await fetch(`${BASE_URL}/detection/${caseId}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(options)
    });
    if (!res.ok) throw new Error(`Detection failed for ${caseId}: ${res.statusText}`);
    return res.json();
  },

  getMaskImageUrl(caseId) {
    return `${BASE_URL}/detection/${caseId}/mask-image`;
  },

  async getSpillPolygons(caseId) {
    const res = await fetch(`${BASE_URL}/detection/${caseId}/polygons`);
    if (!res.ok) return null;
    return res.json();
  },

  async getDetectionSummary(caseId) {
    const res = await fetch(`${BASE_URL}/detection/${caseId}/summary`);
    if (!res.ok) return null;
    return res.json();
  },

  // Module B - Drift Modeling
  async runHindcast(caseId, options = {}) {
    const res = await fetch(`${BASE_URL}/drift/${caseId}/hindcast`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(options)
    });
    if (!res.ok) throw new Error(`Hindcast failed for ${caseId}: ${res.statusText}`);
    return res.json();
  },

  async runForecast(caseId, options = {}) {
    const res = await fetch(`${BASE_URL}/drift/${caseId}/forecast`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(options)
    });
    if (!res.ok) throw new Error(`Forecast failed for ${caseId}: ${res.statusText}`);
    return res.json();
  },

  async getOriginWindow(caseId) {
    const res = await fetch(`${BASE_URL}/drift/${caseId}/origin-window`);
    if (!res.ok) return null;
    return res.json();
  },

  async getHindcastTrajectories(caseId) {
    const res = await fetch(`${BASE_URL}/drift/${caseId}/hindcast-trajectories`);
    if (!res.ok) return null;
    return res.json();
  },

  async getForecastTrajectories(caseId) {
    const res = await fetch(`${BASE_URL}/drift/${caseId}/forecast-trajectories`);
    if (!res.ok) return null;
    return res.json();
  },

  // Module C - Attribution
  async runAttribution(caseId, options = {}) {
    const res = await fetch(`${BASE_URL}/attribution/${caseId}/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(options)
    });
    if (!res.ok) throw new Error(`Attribution failed for ${caseId}: ${res.statusText}`);
    return res.json();
  },

  async getSuspects(caseId) {
    const res = await fetch(`${BASE_URL}/attribution/${caseId}/suspects`);
    if (!res.ok) return null;
    return res.json();
  },

  async getReport(caseId) {
    const res = await fetch(`${BASE_URL}/attribution/${caseId}/report`);
    if (!res.ok) return null;
    return res.json();
  }
};
