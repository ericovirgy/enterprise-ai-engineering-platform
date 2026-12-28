import { api } from "../services/api";
import { useLoad } from "./useLoad";

export function ApprovalInbox() {
	const { data, error, reload, setError } = useLoad(api.approvals);
	const decide = (id: string, decision: "approve" | "reject") =>
		api
			.decide(id, decision)
			.then(reload)
			.catch((e: Error) => setError(e.message));

	return (
		<section>
			<h2>Approval Inbox</h2>
			{error && <p role="alert">{error}</p>}
			{data?.approvals.length === 0 && <p>No approvals yet.</p>}
			{data?.approvals.map((approval) => (
				<article key={approval.approval_id}>
					<h3>
						{approval.tool_name} ({approval.risk_level}): {approval.approval_outcome}
					</h3>
					<pre>{JSON.stringify(approval.approved_arguments, null, 2)}</pre>
					{approval.approval_outcome === "PENDING" && (
						<>
							<button type="button" onClick={() => decide(approval.approval_id, "approve")}>
								Approve
							</button>
							<button type="button" onClick={() => decide(approval.approval_id, "reject")}>
								Reject
							</button>
						</>
					)}
				</article>
			))}
		</section>
	);
}
