import { api } from "../services/api";
import { useLoad } from "./useLoad";

export function AgentRuns() {
	const { data, error, reload } = useLoad(api.runs);
	return (
		<section>
			<h2>Agent Runs</h2>
			<button type="button" onClick={reload}>
				Refresh
			</button>
			{error && <p role="alert">{error}</p>}
			{data?.runs.length === 0 && <p>No runs yet.</p>}
			<table>
				<tbody>
					{data?.runs.map((run) => (
						<tr key={run.run_id}>
							<td>
								<code>{run.run_id}</code>
							</td>
							<td>{run.status}</td>
							<td>{run.tool_proposal}</td>
							<td>{run.tool_result ? String(run.tool_result.ticket_id) : run.error}</td>
						</tr>
					))}
				</tbody>
			</table>
		</section>
	);
}
