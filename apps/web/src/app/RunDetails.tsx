import React, { useState, useEffect } from 'react';
import { agentApi } from '../services/api';

export const RunDetails: React.FC = () => {
  const [runId, setRunId] = useState<string | null>(null);
  const [run, setRun] = useState<any>(null);
  const [timeline, setTimeline] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadRunDetails();
  }, []);

  const loadRunDetails = async () => {
    setLoading(true);
    try {
      const run = await agentApi.getRun(runId!);
      setRun(run);
      const steps: string[] = run.execution_steps || [];
      const newTimeline: { id: number; title: string; status: string; timestamp: string }[] = [];
      steps.forEach((step: string, i: number) => {
        newTimeline.push({
          id: i,
          title: step,
          status: 'pending',
          timestamp: new Date().toISOString()
        });
      });
      setTimeline(newTimeline);
    } catch (e) {
      console.error('Failed to load run details:', e);
    }
    setLoading(false);
  };

  const getStatusFromNode = (node: string): string => {
    const map: Record<string, string> = {
      'human_approval': 'waiting',
      'tool_execution': 'running',
      'result_verification': 'verified',
      'audit_recording': 'recorded',
      'final_response': 'completed'
    };
    return map[node] || 'pending';
  };

  if (!runId) {
    return <div>Select a run from the Agent Runs list and append ?runId=ID to the URL</div>;
  }

  return (
    <div className="run-details">
      <h2>Run Details: {runId}</h2>
      <div>
        <p><strong>Run ID:</strong> {run?.run_id}</p>
        <p><strong>Tenant:</strong> {run?.tenant_id}</p>
        <p><strong>Agent:</strong> {run?.agent_id}</p>
        <p><strong>Status:</strong> {run?.status}</p>
        <p><strong>Current Node:</strong> {run?.current_node}</p>
        <p><strong>Approval State:</strong> {run?.approval_state}</p>
        {run.tool_proposal && <p><strong>Tool Proposal:</strong> {run.tool_proposal}</p>}
        {run.tool_result && <p><strong>Tool Result:</strong> {JSON.stringify(run.tool_result)}</p>}
        {run.error && <p><strong>Error:</strong> {run.error}</p>}
      </div>
      <h3>Execution Timeline</h3>
      {timeline.length > 0 ? (
        <ul>
          {timeline.map((step: any, i: number) => (
            <li key={i}>
              <strong>{step.title}</strong> - {step.status}
            </li>
          ))}
        </ul>
      ) : (
        <p>No timeline events</p>
      )}
      {run?.audit_events && run?.audit_events.length > 0 ? (
        <ul>
          {run.audit_events.map((event: any, index: number) => (
            <li key={index}>
              <strong>{event.action}</strong>: {event.outcome}
            </li>
          ))}
        </ul>
      ) : (
        <p>No audit events</p>
      )}
    </div>
  );
};