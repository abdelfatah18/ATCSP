import { useEffect, useRef } from "react";

// Calls `fn` now and then every `ms` while `enabled`.
export function usePolling(fn, ms, enabled = true) {
  const saved = useRef(fn);
  saved.current = fn;

  useEffect(() => {
    if (!enabled) return undefined;
    let stop = false;
    const tick = async () => {
      if (!stop) await saved.current();
    };
    tick();
    const id = setInterval(tick, ms);
    return () => {
      stop = true;
      clearInterval(id);
    };
  }, [ms, enabled]);
}
