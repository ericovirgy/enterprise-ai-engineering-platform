import { useLoad } from "../app/useLoad";
import { api } from "../services/api";

export function GovernanceOverview() {
	const { data, error } = useLoad(api.dashboard);
	if (error) return <p role="alert">{error}</p>;
	if (!data) return <p>Loading...</p>;
	const metrics: [string, number][] = [
		["AI systems", data.total_ai_systems],
		["Risks", data.total_risks],
		["Open risks", data.open_risks],
		["High priority risks", data.high_priority_risks],
		...Object.entries(data.controls_by_state).map(
			([state, total]): [string, number] => [`Controls ${state}`, total],
		),
	];
	return (
		<section>
			<h2>Governance Center</h2>
			<dl>
				{metrics.map(([label, value]) => (
					<div key={label}>
						<dt>{label}</dt>
						<dd>{value}</dd>
					</div>
				))}
			</dl>
		</section>
	);
}
