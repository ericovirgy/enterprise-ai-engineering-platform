import { renderToStaticMarkup } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";
import { api, setIdentity } from "../services/api";
import App from "./App";

afterEach(() => vi.unstubAllGlobals());

const reply = (status: number, body: unknown) =>
	vi.fn().mockResolvedValue(new Response(JSON.stringify(body), { status }));

describe("application shell", () => {
	it("renders navigation and the agent lab", () => {
		const html = renderToStaticMarkup(<App />);
		for (const text of ["Approvals", "Governance", "Knowledge", "Start run"]) {
			expect(html).toContain(text);
		}
	});
});

describe("api client", () => {
	it("sends the selected demo identity and snake_case fields", async () => {
		const fetchMock = reply(201, { run_id: "r1" });
		vi.stubGlobal("fetch", fetchMock);
		setIdentity("demo-admin");
		await api.startRun("INC-1", "t", "d");
		const [path, init] = fetchMock.mock.calls[0];
		expect(path).toBe("/api/v1/agents/runs");
		expect(new Headers(init.headers).get("Authorization")).toBe("Bearer demo-admin");
		expect(JSON.parse(init.body)).toEqual({ incident_id: "INC-1", title: "t", description: "d" });
	});

	it("surfaces backend errors instead of returning them as data", async () => {
		vi.stubGlobal("fetch", reply(403, { detail: "Insufficient role" }));
		await expect(api.decide("a1", "approve")).rejects.toThrow("403: Insufficient role");
	});
});
