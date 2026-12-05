import React, { useState, useEffect } from 'react';
import { api } from './services/api';
import Sidebar from './components/Sidebar';
import TopHeader from './components/TopHeader';
import DashboardView from './views/DashboardView';
import WorkspaceView from './views/WorkspaceView';
import DetectionView from './views/DetectionView';
import DriftView from './views/DriftView';
import AttributionView from './views/AttributionView';
import DossierView from './views/DossierView';
import SystemStatusView from './views/SystemStatusView';

export default function App() {
  const [cases, setCases] = useState([]);
  const [selectedCaseId, setSelectedCaseId] = useState('CASE-001_MUMBAI_OFFSHORE');
  const [activeTab, setActiveTab] = useState('dashboard');

  // Case Data State
  const [caseData, setCaseData] = useState(null);
  const [sarMetadata, setSarMetadata] = useState(null);
  const [aisTracks, setAisTracks] = useState(null);
  const [oceanCurrents, setOceanCurrents] = useState(null);
  const [windData, setWindData] = useState(null);
  
  // Pipeline Results State
  const [detectionData, setDetectionData] = useState(null);
  const [spillPolygons, setSpillPolygons] = useState(null);
  const [originWindow, setOriginWindow] = useState(null);
  const [hindcastData, setHindcastData] = useState(null);
  const [forecastData, setForecastData] = useState(null);
  const [suspects, setSuspects] = useState([]);
  const [primarySuspect, setPrimarySuspect] = useState(null);
  const [report, setReport] = useState(null);
  const [selectedVesselMmsi, setSelectedVesselMmsi] = useState(null);

  // Loading States
  const [isDetecting, setIsDetecting] = useState(false);
  const [isHindcasting, setIsHindcasting] = useState(false);
  const [isForecasting, setIsForecasting] = useState(false);
  const [isAttributing, setIsAttributing] = useState(false);
  const [isRunningPipeline, setIsRunningPipeline] = useState(false);

  const loadCaseData = async (caseId) => {
    setDetectionData(null);
    setSpillPolygons(null);
    setOriginWindow(null);
    setHindcastData(null);
    setForecastData(null);
    setSuspects([]);
    setPrimarySuspect(null);
    setSelectedVesselMmsi(null);
    setReport(null);

    try {
      const [c, ais, currents, wind, meta] = await Promise.all([
        api.getCase(caseId).catch(() => null),
        api.getAisTracks(caseId).catch(() => null),
        api.getOceanCurrents(caseId).catch(() => null),
        api.getWindVectors(caseId).catch(() => null),
        api.getSarMetadata(caseId).catch(() => null)
      ]);

      setCaseData(c);
      setAisTracks(ais);
      setOceanCurrents(currents);
      setWindData(wind);
      setSarMetadata(meta);

      // Check for existing artifacts in results/ and hindcast/
      const [detSummary, poly, origin, hindcast, forecast, susp, rep] = await Promise.all([
        api.getDetectionSummary(caseId).catch(() => null),
        api.getSpillPolygons(caseId).catch(() => null),
        api.getOriginWindow(caseId).catch(() => null),
        api.getHindcastTrajectories(caseId).catch(() => null),
        api.getForecastTrajectories(caseId).catch(() => null),
        api.getSuspects(caseId).catch(() => null),
        api.getReport(caseId).catch(() => null)
      ]);

      setDetectionData(detSummary ? { status: 'SUCCESS', summary: detSummary, polygons: poly } : null);
      setSpillPolygons(poly);
      setOriginWindow(origin);
      setHindcastData(hindcast);
      setForecastData(forecast);
      if (susp && susp.length > 0) {
        setSuspects(susp);
        setPrimarySuspect(susp[0]);
        setSelectedVesselMmsi(susp[0].mmsi);
      } else {
        setSuspects([]);
        setPrimarySuspect(null);
        setSelectedVesselMmsi(null);
      }
      setReport(rep);

    } catch (err) {
      console.error('Error loading case artifacts:', err);
    }
  };

  // Initial Load: Cases
  useEffect(() => {
    api.listCases()
      .then((data) => {
        if (data && data.length > 0) {
          setCases(data);
        }
      })
      .catch((err) => console.error('Failed to list cases:', err));
  }, []);

  // Load Case Details whenever selectedCaseId changes
  useEffect(() => {
    if (!selectedCaseId) return;
    loadCaseData(selectedCaseId);
  }, [selectedCaseId]);

  // Module A: Detection
  const handleRunDetection = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsDetecting(true);
    try {
      const res = await api.runDetection(selectedCaseId, options);
      setDetectionData(res);
      if (res.polygons) setSpillPolygons(res.polygons);
    } catch (err) {
      console.error('Detection error:', err);
    } finally {
      setIsDetecting(false);
    }
  };

  // Module B: Backward Hindcast
  const handleRunHindcast = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsHindcasting(true);
    try {
      const res = await api.runHindcast(selectedCaseId, options);
      setHindcastData(res);
      if (res.origin_window) setOriginWindow(res.origin_window);
    } catch (err) {
      console.error('Hindcast error:', err);
    } finally {
      setIsHindcasting(false);
    }
  };

  // Module B: Forward Forecast
  const handleRunForecast = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsForecasting(true);
    try {
      const res = await api.runForecast(selectedCaseId, options);
      setForecastData(res);
    } catch (err) {
      console.error('Forecast error:', err);
    } finally {
      setIsForecasting(false);
    }
  };

  // Module C: Attribution
  const handleRunAttribution = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsAttributing(true);
    try {
      const res = await api.runAttribution(selectedCaseId, options);
      if (res.ranked_suspects) {
        setSuspects(res.ranked_suspects);
        setPrimarySuspect(res.primary_suspect || res.ranked_suspects[0]);
        setSelectedVesselMmsi((res.primary_suspect || res.ranked_suspects[0])?.mmsi);
      }
      const rep = await api.getReport(selectedCaseId).catch(() => null);
      if (rep) setReport(rep);
    } catch (err) {
      console.error('Attribution error:', err);
    } finally {
      setIsAttributing(false);
    }
  };

  // Auto-Run Full Pipeline across Modules
  const handleAutoRunPipeline = async () => {
    if (!selectedCaseId || isRunningPipeline) return;
    setIsRunningPipeline(true);

    try {
      // 1. Validate
      await api.validateCase(selectedCaseId);

      // 2. Detection
      const detRes = await api.runDetection(selectedCaseId, {
        model_id: 'unet_sar_v1',
        filter_type: 'lee',
        filter_window: 5,
        confidence_threshold: 0.50
      });
      setDetectionData(detRes);
      if (detRes.polygons) setSpillPolygons(detRes.polygons);

      // 3. Hindcast & Forecast
      const hindRes = await api.runHindcast(selectedCaseId, { hindcast_hours: 5.0, num_particles: 80 });
      setHindcastData(hindRes);
      if (hindRes.origin_window) setOriginWindow(hindRes.origin_window);

      const foreRes = await api.runForecast(selectedCaseId, { forecast_hours: 18.0, num_particles: 60 });
      setForecastData(foreRes);

      // 4. Attribution
      const attrRes = await api.runAttribution(selectedCaseId, {});
      if (attrRes.ranked_suspects) {
        setSuspects(attrRes.ranked_suspects);
        setPrimarySuspect(attrRes.primary_suspect || attrRes.ranked_suspects[0]);
        setSelectedVesselMmsi((attrRes.primary_suspect || attrRes.ranked_suspects[0])?.mmsi);
      }

      // 5. Report
      const rep = await api.getReport(selectedCaseId).catch(() => null);
      if (rep) setReport(rep);

      // Switch to attribution view
      setActiveTab('attribution');

    } catch (err) {
      console.error('Auto-Run Pipeline failed:', err);
    } finally {
      setIsRunningPipeline(false);
    }
  };

  const getActiveTabTitle = () => {
    switch (activeTab) {
      case 'dashboard': return 'Surveillance Dashboard';
      case 'workspace': return 'Investigation Workspace';
      case 'detection': return 'SAR Detection Studio';
      case 'drift': return 'Lagrangian Drift Analysis';
      case 'attribution': return 'AIS Vessel Attribution';
      case 'dossier': return 'Forensic Dossier Export';
      case 'system': return 'System Status & Spatial Engine';
      default: return '';
    }
  };

  return (
    <div className="flex bg-background h-screen overflow-hidden text-on-background">
      {/* SideNavBar */}
      <Sidebar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        caseId={selectedCaseId}
      />

      {/* Main Column */}
      <div className="flex-1 flex flex-col h-screen overflow-hidden">
        {/* TopAppBar */}
        <TopHeader
          cases={cases}
          selectedCaseId={selectedCaseId}
          onSelectCase={setSelectedCaseId}
          isRunningPipeline={isRunningPipeline}
          onAutoRunPipeline={handleAutoRunPipeline}
          activeTabTitle={getActiveTabTitle()}
        />

        {/* Content Views Area */}
        <main className="ml-[320px] pt-16 flex-1 h-[calc(100vh-64px)] overflow-hidden bg-background">
          {activeTab === 'dashboard' && (
            <DashboardView
              cases={cases}
              selectedCaseId={selectedCaseId}
              onSelectCase={setSelectedCaseId}
              onOpenWorkspace={() => setActiveTab('workspace')}
              detectionData={detectionData}
              suspects={suspects}
              aisTracks={aisTracks}
              report={report}
            />
          )}

          {activeTab === 'workspace' && (
            <WorkspaceView
              caseId={selectedCaseId}
              caseData={caseData}
              aisTracks={aisTracks}
              oceanCurrents={oceanCurrents}
              windData={windData}
              spillPolygons={spillPolygons}
              originWindow={originWindow}
              hindcastData={hindcastData}
              forecastData={forecastData}
              onNavigateToTab={setActiveTab}
              onRunDetection={() => handleRunDetection()}
              onRunHindcast={() => handleRunHindcast()}
              onRunAttribution={() => handleRunAttribution()}
              isDetecting={isDetecting}
              isHindcasting={isHindcasting}
              isAttributing={isAttributing}
            />
          )}

          {activeTab === 'detection' && (
            <DetectionView
              caseId={selectedCaseId}
              caseData={caseData}
              detectionData={detectionData}
              onRunDetection={handleRunDetection}
              isDetecting={isDetecting}
              spillPolygons={spillPolygons}
              sarMetadata={sarMetadata}
            />
          )}

          {activeTab === 'drift' && (
            <DriftView
              caseId={selectedCaseId}
              caseData={caseData}
              originWindow={originWindow}
              hindcastData={hindcastData}
              forecastData={forecastData}
              spillPolygons={spillPolygons}
              onRunHindcast={handleRunHindcast}
              onRunForecast={handleRunForecast}
              isHindcasting={isHindcasting}
              isForecasting={isForecasting}
            />
          )}

          {activeTab === 'attribution' && (
            <AttributionView
              caseId={selectedCaseId}
              caseData={caseData}
              suspects={suspects}
              primarySuspect={primarySuspect}
              originWindow={originWindow}
              aisTracks={aisTracks}
              spillPolygons={spillPolygons}
              onRunAttribution={handleRunAttribution}
              isAttributing={isAttributing}
              onNavigateToTab={setActiveTab}
              selectedVesselMmsi={selectedVesselMmsi}
              onSelectVessel={setSelectedVesselMmsi}
            />
          )}

          {activeTab === 'dossier' && (
            <DossierView
              caseId={selectedCaseId}
              caseData={caseData}
              report={report}
              primarySuspect={primarySuspect}
              originWindow={originWindow}
              detectionData={detectionData}
            />
          )}

          {activeTab === 'system' && (
            <SystemStatusView />
          )}
        </main>
      </div>
    </div>
  );
}
