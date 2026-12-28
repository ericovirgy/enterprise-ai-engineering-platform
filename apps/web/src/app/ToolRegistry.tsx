import React, { useState, useEffect } from 'react';
import { toolApi } from '../services/api';

export const ToolRegistry: React.FC = () => {
  const [tools, setTools] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTools();
  }, []);

  const loadTools = async () => {
    setLoading(true);
    try {
      const data = await toolApi.listTools();
      setTools(data.tools || []);
    } catch (e) {
      console.error('Failed to load tools:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="tool-registry">
      <h2>Tool Registry</h2>
      <button
        className="btn-secondary"
        onClick={loadTools}
      >
        {loading ? 'Loading...' : 'Refresh'}
      </button>

      {loading && <p>Loading...</p>}

      {tools.length === 0 && <p>No tools registered.</p>}

      <table>
        <thead>
          <tr>
            <th>Name</th>
            <th>Description</th>
            <th>Risk Level</th>
            <th>Scope</th>
            <th>Read/Write</th>
            <th>Approval Required</th>
          </tr>
        </thead>
        <tbody>
          {tools.map((tool) => (
            <tr key={tool.name}>
              <td>{tool.name}</td>
              <td>{tool.description}</td>
              <td>
                <span className={`risk-${tool.risk_level.toLowerCase()}`}>
                  {tool.risk_level}
                </span>
              </td>
              <td>{tool.scope}</td>
              <td>{tool.read_write}</td>
              <td>{tool.approval_required ? 'Yes' : 'No'}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};