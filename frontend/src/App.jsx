import React, { useState, useEffect } from 'react';
import { api } from './services/api';
import Navbar from './components/Navbar';
import PipelineStepper from './components/PipelineStepper';
import PreFlightView from './views/PreFlightView';
import DetectionView from './views/DetectionView';
import DriftView from './views/DriftView';
import AttributionView from './views/AttributionView';
import DossierView from './views/DossierView';

export default function App() {
  const [cases, setCases] = useState([]);
  const [selectedCaseId, setSelectedCaseId] = useState('CASE-001_MUMBAI_OFFSHORE');
  const [activeTab, setActiveTab] = useState('preflight');

  // Case Data State
  const [caseData, setCaseData] = useState(null);
  const [validationReport, setValidationReport] = useState(null);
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
  const [isValidating, setIsValidating] = useState(false);
  const [isDetecting, setIsDetecting] = useState(false);
  const [isHindcasting, setIsHindcasting] = useState(false);
  const [isForecasting, setIsForecasting] = useState(false);
  const [isAttributing, setIsAttributing] = useState(false);
  const [isRunningPipeline, setIsRunningPipeline] = useState(false);

  // Initial Load: Cases
  useEffect(() => {
    api.listCases()
      .then((data) => {
        if (data && data.length > 0) {
          setCases(data);
          if (!selectedCaseId) {
            setSelectedCaseId(data[0].case_id);
          }
        }
      })
      .catch((err) => console.error('Failed to load cases:', err));
  }, []);

  // Load Case Details whenever selectedCaseId changes
  useEffect(() => {
    if (!selectedCaseId) return;

    loadCaseData(selectedCaseId);
  }, [selectedCaseId]);

  const loadCaseData = async (caseId) => {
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

      // Check for existing artifacts in results/
      const [poly, origin, hindcast, susp, rep] = await Promise.all([
        api.getSpillPolygons(caseId).catch(() => null),
        api.getOriginWindow(caseId).catch(() => null),
        api.getHindcastTrajectories(caseId).catch(() => null),
        api.getSuspects(caseId).catch(() => null),
        api.getReport(caseId).catch(() => null)
      ]);

      setSpillPolygons(poly);
      setOriginWindow(origin);
      setHindcastData(hindcast);
      if (susp && susp.length > 0) {
        setSuspects(susp);
        setPrimarySuspect(susp[0]);
        setSelectedVesselMmsi(susp[0].mmsi);
      }
      setReport(rep);

    } catch (err) {
      console.error('Error loading case artifacts:', err);
    }
  };

  // Module 0 Action: Run Validation
  const handleRunValidation = async () => {
    if (!selectedCaseId) return;
    setIsValidating(true);
    try {
      const rep = await api.validateCase(selectedCaseId);
      setValidationReport(rep);
    } catch (err) {
      console.error('Validation error:', err);
    } finally {
      setIsValidating(false);
    }
  };

  // Module A Action: Run Detection
  const handleRunDetection = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsDetecting(true);
    try {
      const res = await api.runDetection(selectedCaseId, options);
      setDetectionData(res);
      if (res.polygons) {
        setSpillPolygons(res.polygons);
      }
    } catch (err) {
      console.error('Detection error:', err);
    } finally {
      setIsDetecting(false);
    }
  };

  // Module B Action: Run Backward Hindcast
  const handleRunHindcast = async (options = {}) => {
    if (!selectedCaseId) return;
    setIsHindcasting(true);
    try {
      const res = await api.runHindcast(selectedCaseId, options);
      setHindcastData(res);
      if (res.origin_window) {
        setOriginWindow(res.origin_window);
      }
    } catch (err) {
      console.error('Hindcast error:', err);
    } finally {
      setIsHindcasting(false);
    }
  };

  // Module B Action: Run Forward Forecast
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

  // Module C Action: Run Attribution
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
      // Load updated report
      const rep = await api.getReport(selectedCaseId).catch(() => null);
      if (rep) setReport(rep);
    } catch (err) {
      console.error('Attribution error:', err);
    } finally {
      setIsAttributing(false);
    }
  };

  // Auto-Run Full Pipeline from M0 to MC
  const handleAutoRunPipeline = async () => {
    if (!selectedCaseId || isRunningPipeline) return;
    setIsRunningPipeline(true);

    try {
      // Step 1: Validate
      const valRes = await api.validateCase(selectedCaseId);
      setValidationReport(valRes);

      // Step 2: Detection
      const detRes = await api.runDetection(selectedCaseId, {
        model_id: 'unet_sar_v1',
        filter_type: 'lee',
        filter_window: 5,
        confidence_threshold: 0.50
      });
      setDetectionData(detRes);
      if (detRes.polygons) setSpillPolygons(detRes.polygons);

      // Step 3: Hindcast & Forecast
      const hindRes = await api.runHindcast(selectedCaseId, { hindcast_hours: 5.0, num_particles: 80 });
      setHindcastData(hindRes);
      if (hindRes.origin_window) setOriginWindow(hindRes.origin_window);

      const foreRes = await api.runForecast(selectedCaseId, { forecast_hours: 18.0, num_particles: 60 });
      setForecastData(foreRes);

      // Step 4: Attribution
      const attrRes = await api.runAttribution(selectedCaseId, {});
      if (attrRes.ranked_suspects) {
        setSuspects(attrRes.ranked_suspects);
        setPrimarySuspect(attrRes.primary_suspect || attrRes.ranked_suspects[0]);
        setSelectedVesselMmsi((attrRes.primary_suspect || attrRes.ranked_suspects[0])?.mmsi);
      }

      // Step 5: Report
      const rep = await api.getReport(selectedCaseId).catch(() => null);
      if (rep) setReport(rep);

      // Switch to attribution view
      setActiveTab('attribution');

    } catch (err) {
      console.error('Pipeline Auto-Run failed:', err);
    } finally {
      setIsRunningPipeline(false);
    }
  };

  // Status flags for pipeline stepper
  const pipelineStatus = {
    validated: !!validationReport,
    detected: !!detectionData || !!spillPolygons,
    drift_computed: !!originWindow || !!hindcastData,
    attributed: suspects.length > 0,
    report_ready: !!report || !!primarySuspect
  };

  return (
    <div className="app-container">
      <Navbar
        cases={cases}
        selectedCaseId={selectedCaseId}
        onSelectCase={setSelectedCaseId}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        onAutoRunPipeline={handleAutoRunPipeline}
        isRunningPipeline={isRunningPipeline}
        pipelineStatus={pipelineStatus}
      />

      <PipelineStepper 
        status={pipelineStatus}
        activeTab={activeTab}
        setActiveTab={setActiveTab}
      />

      <main style={{ flex: 1, display: 'flex', flexDirection: 'column' }}>
        {activeTab === 'preflight' && (
          <PreFlightView
            caseData={caseData}
            validationReport={validationReport}
            onRunValidation={handleRunValidation}
            isValidating={isValidating}
            aisTracks={aisTracks}
            oceanCurrents={oceanCurrents}
            windData={windData}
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
      </main>
    </div>
  );
}
