import React, { useState, useEffect } from 'react';
import { approvalApi } from '../services/api';

export const ApprovalInbox: React.FC = () => {
  const [approvals, setApprovals] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);

  const loadApprovals = async () => {
    setLoading(true);
    try {
      const data = await approvalApi.listApprovals();
      setApprovals(data.approvals || []);
    } catch (e) {
      console.error('Failed to load approvals:', e);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="approval-inbox">
      <h2>Approval Inbox</h2>
      <button
        className="btn-secondary"
        onClick={loadApprovals}
      >
        {loading ? 'Loading...' : 'Refresh Approvals'}
      </button>

      {loading && <p>Loading...</p>}

      {approvals.length === 0 && <p>No pending approvals.</p>}

      <table>
        <thead>
          <tr>
            <th>Approval ID</th>
            <th>Tool</th>
            <th>Risk Level</th>
            <th>Tenant</th>
            <th>Status</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {approvals.map((approval) => (
            <tr key={approval.approval_id}>
              <td>{approval.approval_id}</td>
              <td>{approval.tool_name}</td>
              <td>
                <span className={`risk-${approval.risk_level.toLowerCase()}`}>
                  {approval.risk_level}
                </span>
              </td>
              <td>{approval.tenant_id}</td>
              <td>
                <span className={`status-${approval.approval_outcome.toLowerCase()}`}>
                  {approval.approval_outcome}
                </span>
              </td>
              <td>
                <button
                  onClick={() => window.location.href = `/approval/${approval.approval_id}`}
                  title="View Details"
                >
                  View
                </button>
                <button
                  onClick={() => approvalApi.approveApproval(approval.approval_id, 1)}
                  title="Approve"
                  style={{ marginRight: '5px' }}
                >
                  Approve
                </button>
                <button
                  onClick={() => approvalApi.rejectApproval(approval.approval_id, 1)}
                  title="Reject"
                >
                  Reject
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
};
