import { type FormEvent, useState } from "react";
import { type AgentRun, api } from "../services/api";

export function AgentLab() {
	const [run, setRun] = useState<AgentRun | null>(null);
	const [error, setError] = useState<string | null>(null);

	const submit = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		const form = new FormData(event.currentTarget);
		setError(null);
		api
			.startRun(String(form.get("incident")), String(form.get("title")), String(form.get("description")))
			.then(setRun)
			.catch((e: Error) => setError(e.message));
	};

	return (
		<section>
			<h2>Agent Lab</h2>
			<p>Deterministic DEMO agent: no language model and no external system is involved.</p>
			<form onSubmit={submit}>
				<input name="incident" defaultValue="INC-001" pattern="[A-Za-z0-9_\-]+" required />
				<input name="title" defaultValue="Network link down" required />
				<textarea name="description" defaultValue="Synthetic incident for the demo." required />
				<button type="submit">Start run</button>
			</form>
			{error && <p role="alert">{error}</p>}
			{run && (
				<p>
					Run <code>{run.run_id}</code>: <strong>{run.status}</strong>. Switch to demo-approver
					and open Approvals.
				</p>
			)}
		</section>
	);
}
