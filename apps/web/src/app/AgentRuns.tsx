import React, { useState, useEffect } from 'react';
import { agentApi } from '../services/api';

export const AgentRuns: React.FC = () => {
  const [runs, setRuns] = useState<any[]>([]);
  const [filterTenant, setFilterTenant] = useState<number | null>(null);
  const [filterStatus, setFilterStatus] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const loadRuns = async () => {
    setLoading(true);
    try {
      const data = await agentApi.listRuns(filterTenant, filterStatus);
      setRuns(data.runs || []);
    } catch (e) {
      console.error('Failed to load runs:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="agent-runs">
      <h2>Agent Runs</h2>
      <div className="filters-section">
        <div className="filter-group">
          <label>Tenant ID</label>
          <select
            value={filterTenant ?? ''}
            onChange={e => setFilterTenant(e.target.value ? Number(e.target.value) : null)}
          >
            <option value="">All Tenants</option>
            <option value={1}>Tenant 1</option>
            <option value={2}>Tenant 2</option>
          </select>
        </div>
        <div className="filter-group">
          <label>Status</label>
          <select
            value={filterStatus ?? ''}
            onChange={e => setFilterStatus(e.target.value || null)}
          >
            <option value="">All Statuses</option>
            <option value="RUNNING">Running</option>
            <option value="WAITING_FOR_APPROVAL">Waiting for Approval</option>
            <option value="APPROVED">Approved</option>
            <option value="REJECTED">Rejected</option>
            <option value="COMPLETED">Completed</option>
            <option value="FAILED">Failed</option>
            <option value="EXPIRED">Expired</option>
          </select>
        </div>
        <button className="btn-secondary" onClick={loadRuns}>Refresh</button>
      </div>

      {loading && <p>Loading...</p>}

      {runs.length === 0 && <p>No runs found.</p>}

      <table>
        <thead>
          <tr>
            <th>Run ID</th>
            <th>Tenant</th>
            <th>Agent</th>
            <th>Status</th>
            <th>Created</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {runs.map((run) => (
            <tr key={run.run_id}>
              <td>{run.run_id}</td>
              <td>{run.tenant_id}</td>
              <td>{run.agent_id}</td>
              <td>
                <span className={`status-${run.status.toLowerCase()}`}>
                  {run.status}
                </span>
              </td>
              <td>{run.created_at}</td>
              <td>
                <button onClick={() => window.location.href = `/agent-runs/${run.run_id}`}>Details</button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};