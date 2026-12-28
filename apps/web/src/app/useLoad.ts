import { useCallback, useEffect, useState } from "react";

export function useLoad<T>(load: () => Promise<T>) {
	const [data, setData] = useState<T | null>(null);
	const [error, setError] = useState<string | null>(null);
	const reload = useCallback(() => {
		setError(null);
		load()
			.then(setData)
			.catch((e: Error) => setError(e.message));
	}, [load]);
	useEffect(reload, [reload]);
	return { data, error, reload, setError };
}
