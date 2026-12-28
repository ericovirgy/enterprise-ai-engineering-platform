import React, { useState, useEffect } from 'react';
import { agentApi } from '../services/api';

interface IncidentRequest {
  incidentId: string;
  tenantId: number;
  title: string;
  description: string;
}

export const AgentLab: React.FC = () => {
  const [incident, setIncident] = useState<IncidentRequest>({
    incidentId: '',
    tenantId: 1,
    title: '',
    description: ''
  });
  const [status, setStatus] = useState<'idle' | 'submitting' | 'running' | 'completed' | 'error'>('idle');
  const [result, setResult] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async () => {
    setStatus('submitting');
    try {
      const run = await agentApi.submitRun(
        incident.incidentId,
        incident.tenantId,
        incident.title,
        incident.description
      );
      setStatus('running');
      // Poll for status
      const checkStatus = async () => {
        const runStatus = await agentApi.getRun(run.run_id);
        setStatus(runStatus.status as any);
        setResult(runStatus);
        if (runStatus.status === 'COMPLETED' || runStatus.status === 'FAILED' || runStatus.status === 'REJECTED' || runStatus.status === 'EXPIRED') {
          return;
        }
        setTimeout(checkStatus, 2000);
      };
      checkStatus();
    } catch (e) {
      setError((e as Error).message);
      setStatus('error');
    }
  };

  return (
    <div className="agent-lab">
      <h2>Agent Lab</h2>
      <div className="form-section">
        <h3>Submit Incident Request</h3>
        <div className="form-group">
          <label>Incident ID</label>
          <input
            value={incident.incidentId}
            onChange={e => setIncident({ ...incident, incidentId: e.target.value })}
            placeholder="INC-001"
          />
        </div>
        <div className="form-group">
          <label>Tenant ID</label>
          <input
            value={incident.tenantId}
            onChange={e => setIncident({ ...incident, tenantId: Number(e.target.value) })}
            type="number"
            min="1"
          />
        </div>
        <div className="form-group">
          <label>Title</label>
          <input
            value={incident.title}
            onChange={e => setIncident({ ...incident, title: e.target.value })}
          />
        </div>
        <div className="form-group">
          <label>Description</label>
          <textarea
            value={incident.description}
            onChange={e => setIncident({ ...incident, description: e.target.value })}
            rows={3}
          />
        </div>
        <button
          className="btn-primary"
          onClick={handleSubmit}
          disabled={status !== 'idle'}
        >
          {status === 'idle' ? 'Submit Agent Run' : status === 'running' ? 'Running...' : 'Error'}
        </button>
      </div>
      {error && <div className="error">{error}</div>}
      {status === 'running' && result && (
        <div className="result-section">
          <h3>Execution Result</h3>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </div>
      )}
    </div>
  );
};
