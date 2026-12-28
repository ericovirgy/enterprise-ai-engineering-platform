import react from "@vitejs/plugin-react";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
	const api = loadEnv(mode, ".", "").API_PROXY_TARGET || "http://127.0.0.1:8000";
	return {
		plugins: [react()],
		base: "/",
		server: {
			port: 5173,
			host: "127.0.0.1",
			proxy: { "/api": api, "/v1": api, "/health": api },
		},
	};
});
