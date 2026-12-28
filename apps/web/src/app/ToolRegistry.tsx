import { api } from "../services/api";
import { useLoad } from "./useLoad";

export function ToolRegistry() {
	const tools = useLoad(api.tools);
	const audit = useLoad(api.audit);
	return (
		<section>
			<h2>Tool Registry</h2>
			{tools.error && <p role="alert">{tools.error}</p>}
			<ul>
				{tools.data?.tools.map((tool) => (
					<li key={tool.name}>
						<strong>{tool.name}</strong> ({tool.risk_level}
						{tool.approval_required ? ", approval required" : ""}): {tool.description}
					</li>
				))}
			</ul>
			<h2>Audit Trail</h2>
			{audit.error && <p role="alert">{audit.error} (requires approver or admin)</p>}
			<ul>
				{audit.data?.events.map((event) => (
					<li key={event.id}>
						{event.created_at} user {event.user_id}: {event.action} ({event.outcome})
					</li>
				))}
			</ul>
		</section>
	);
}
