import { useState } from "react";
import { GovernanceOverview } from "../pages/GovernanceOverview";
import { DEMO_IDENTITIES, type Identity, setIdentity } from "../services/api";
import { AgentLab } from "./AgentLab";
import { AgentRuns } from "./AgentRuns";
import { ApprovalInbox } from "./ApprovalInbox";
import { Knowledge } from "./Knowledge";
import { SecurityPolicies } from "./SecurityPolicies";
import { ToolRegistry } from "./ToolRegistry";

const VIEWS = {
	"Agent Lab": AgentLab,
	"Agent Runs": AgentRuns,
	Approvals: ApprovalInbox,
	Knowledge,
	Governance: GovernanceOverview,
	Tools: ToolRegistry,
	Security: SecurityPolicies,
};

function App() {
	const [view, setView] = useState<keyof typeof VIEWS>("Agent Lab");
	const [identity, setCurrent] = useState<Identity>("demo-operator");
	const View = VIEWS[view];

	return (
		<div className="app">
			<header className="header">
				<span className="logo">Enterprise AI Platform</span>
				<label>
					DEMO identity{" "}
					<select
						value={identity}
						onChange={(event) => {
							const value = event.target.value as Identity;
							setIdentity(value);
							setCurrent(value);
						}}
					>
						{DEMO_IDENTITIES.map((name) => (
							<option key={name}>{name}</option>
						))}
					</select>
				</label>
			</header>
			<nav>
				{(Object.keys(VIEWS) as (keyof typeof VIEWS)[]).map((name) => (
					<button
						type="button"
						key={name}
						aria-current={name === view}
						onClick={() => setView(name)}
					>
						{name}
					</button>
				))}
			</nav>
			<main>
				<View key={identity} />
			</main>
		</div>
	);
}

export default App;
