export const API_BASE = '/api/v1';

export interface AgentRun {
  run_id: string;
  tenant_id: number;
  user_id: number | null;
  agent_id: string;
  status: 'RUNNING' | 'WAITING_FOR_APPROVAL' | 'APPROVED' | 'REJECTED' | 'COMPLETED' | 'FAILED' | 'EXPIRED';
  current_node: string;
  tool_proposal: string | null;
  approval_state: 'PENDING' | 'APPROVED' | 'REJECTED' | 'EXPIRED';
  tool_result: any | null;
  error: string | null;
  created_at: string;
}

export interface Approval {
  approval_id: string;
  run_id: string;
  tenant_id: number;
  user_id: number | null;
  tool_name: string;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  approved_arguments: any;
  argument_hash: string;
  expires_at: string;
  approver_user_id: number | null;
  approval_outcome: 'PENDING' | 'APPROVED' | 'REJECTED' | 'EXPIRED';
  used_for_run_id: string | null;
  created_at: string;
}

export interface ToolDefinition {
  name: string;
  description: string;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  scope: 'TENANT' | 'GLOBAL';
  read_write: 'READ' | 'WRITE';
  approval_required: boolean;
}

export interface AuditEvent {
  run_id: string;
  tenant_id: number;
  agent_id: string;
  action: string;
  outcome: string;
  timestamp: string;
}

// Agent runs API
export const agentApi = {
  listRuns: async (tenantId?: number, status?: string) => {
    const params = new URLSearchParams();
    if (tenantId) params.append('tenantId', tenantId.toString());
    if (status) params.append('status', status);
    const response = await fetch(`${API_BASE}/agents/runs?${params}`);
    return response.json();
  },

  getRun: async (runId: string) => {
    const response = await fetch(`${API_BASE}/agents/runs/${runId}`);
    if (!response.ok) throw new Error('Run not found');
    return response.json();
  },

  submitRun: async (incidentId: string, tenantId: number, title: string, description: string, userId?: number) => {
    const response = await fetch(`${API_BASE}/agents/runs`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ incidentId, tenantId, title, description, userId })
    });
    if (!response.ok) throw new Error('Failed to submit run');
    return response.json();
  }
};

// Approvals API
export const approvalApi = {
  listApprovals: async (tenantId?: number) => {
    const params = new URLSearchParams();
    if (tenantId) params.append('tenantId', tenantId.toString());
    const response = await fetch(`${API_BASE}/approvals?${params}`);
    return response.json();
  },

  getApproval: async (approvalId: string) => {
    const response = await fetch(`${API_BASE}/approvals/${approvalId}`);
    if (!response.ok) throw new Error('Approval not found');
    return response.json();
  },

  approveApproval: async (approvalId: string, approverUserId: number) => {
    const response = await fetch(`${API_BASE}/approvals/${approvalId}/approve`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ approverUserId })
    });
    return response.json();
  },

  rejectApproval: async (approvalId: string, replacerUserId: number) => {
    const response = await fetch(`${API_BASE}/approvals/${approvalId}/reject`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ replacerUserId })
    });
    return response.json();
  }
};

// Tool Registry API
export const toolApi = {
  listTools: async () => {
    const response = await fetch(`${API_BASE}/tool-registry`);
    return response.json();
  }
};

// Audit API
export const auditApi = {
  listEvents: async () => {
    const response = await fetch(`${API_BASE}/audit-events`);
    return response.json();
  }
};
