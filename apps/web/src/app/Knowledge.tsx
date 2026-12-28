import { type FormEvent, useState } from "react";
import { type Answer, api } from "../services/api";

export function Knowledge() {
	const [answer, setAnswer] = useState<Answer | null>(null);
	const [message, setMessage] = useState<string | null>(null);
	const fail = (e: Error) => setMessage(e.message);

	const ask = (event: FormEvent<HTMLFormElement>) => {
		event.preventDefault();
		setMessage(null);
		setAnswer(null);
		const query = String(new FormData(event.currentTarget).get("query"));
		api.ask(query).then(setAnswer).catch(fail);
	};

	return (
		<section>
			<h2>Knowledge</h2>
			<p>Requires a local Ollama with the embedding and chat models.</p>
			<input
				type="file"
				accept=".pdf,.docx,.txt,.md"
				onChange={(event) => {
					const file = event.target.files?.[0];
					if (file) {
						setMessage("Processing...");
						api
							.upload(file)
							.then((doc) => setMessage(`Indexed ${doc.name}`))
							.catch(fail);
					}
				}}
			/>
			<form onSubmit={ask}>
				<input name="query" placeholder="Ask about your documents" required />
				<button type="submit">Ask</button>
			</form>
			{message && <p>{message}</p>}
			{answer && (
				<article>
					<p>{answer.answer}</p>
					<ol>
						{answer.citations.map((c) => (
							<li key={c.index}>
								{c.document_title} {c.section}
							</li>
						))}
					</ol>
				</article>
			)}
		</section>
	);
}
