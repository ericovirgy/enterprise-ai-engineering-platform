// Thin client for the backend. In DEMO mode the bearer token is a public,
// well-known demo identity, not a credential.

export const DEMO_IDENTITIES = [
	"demo-operator",
	"demo-approver",
	"demo-admin",
	"demo-other-tenant",
] as const;
export type Identity = (typeof DEMO_IDENTITIES)[number];

let identity: Identity = "demo-operator";
export const setIdentity = (value: Identity) => {
	identity = value;
};

export interface AgentRun {
	run_id: string;
	status: string;
	current_node: string | null;
	tool_proposal: string | null;
	approval_state: string | null;
	tool_result: Record<string, unknown> | null;
	error: string | null;
	created_at: string | null;
	approval_id?: string | null;
}

export interface Approval {
	approval_id: string;
	run_id: string;
	user_id: number | null;
	tool_name: string;
	risk_level: string;
	approved_arguments: Record<string, unknown>;
	expires_at: string;
	approval_outcome: string;
}

export interface Tool {
	name: string;
	description: string;
	risk_level: string;
	approval_required: boolean;
}

export interface AuditEvent {
	id: number;
	action: string;
	outcome: string | null;
	user_id: number | null;
	created_at: string | null;
}

export interface DashboardSummary {
	total_ai_systems: number;
	total_risks: number;
	open_risks: number;
	high_priority_risks: number;
	controls_by_state: Record<string, number>;
}

export interface Answer {
	answer: string;
	grounded: boolean;
	citations: { index: number; document_title: string; section: string | null }[];
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
	const headers = new Headers(init.headers);
	headers.set("Authorization", `Bearer ${identity}`);
	if (typeof init.body === "string") {
		headers.set("Content-Type", "application/json");
	}
	const response = await fetch(path, { ...init, headers });
	const body = await response.json().catch((): null => null);
	if (!response.ok) {
		const detail = typeof body?.detail === "string" ? body.detail : response.statusText;
		throw new Error(`${response.status}: ${detail}`);
	}
	return body as T;
}

export const api = {
	startRun: (incident_id: string, title: string, description: string) =>
		request<AgentRun>("/api/v1/agents/runs", {
			method: "POST",
			body: JSON.stringify({ incident_id, title, description }),
		}),
	runs: () => request<{ runs: AgentRun[] }>("/api/v1/agents/runs"),
	approvals: () => request<{ approvals: Approval[] }>("/api/v1/approvals"),
	decide: (id: string, decision: "approve" | "reject") =>
		request<{ run_status: string }>(`/api/v1/approvals/${encodeURIComponent(id)}/${decision}`, {
			method: "POST",
		}),
	tools: () => request<{ tools: Tool[] }>("/api/v1/tool-registry"),
	audit: () => request<{ events: AuditEvent[] }>("/api/v1/audit-events"),
	dashboard: () => request<DashboardSummary>("/api/v1/governance/dashboard/summary"),
	upload: (file: File) => {
		const form = new FormData();
		form.append("file", file);
		return request<{ name: string }>("/v1/knowledge/documents", { method: "POST", body: form });
	},
	ask: (query: string) =>
		request<Answer>("/v1/knowledge/query", { method: "POST", body: JSON.stringify({ query }) }),
};
