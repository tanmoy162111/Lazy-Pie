import { useEffect, useRef, useState } from "react";

interface UseSSEOptions {
  lastEventId?: string;
}

interface UseSSEReturn {
  connected: boolean;
  lastEventId: string;
}

export function useSSE(
  url: string,
  onMessage: (data: string) => void,
  options: UseSSEOptions = {}
): UseSSEReturn {
  const [connected, setConnected] = useState(false);
  const [lastEventId, setLastEventId] = useState(options.lastEventId ?? "");
  const backoffRef = useRef(1000);
  const esRef = useRef<EventSource | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;

    function connect() {
      if (!mountedRef.current) return;
      const fullUrl = lastEventId ? `${url}?lastEventId=${lastEventId}` : url;
      const es = new EventSource(fullUrl);
      esRef.current = es;

      es.onopen = () => {
        if (!mountedRef.current) return;
        setConnected(true);
        backoffRef.current = 1000;
      };

      es.onmessage = (e) => {
        if (!mountedRef.current) return;
        if (e.lastEventId) setLastEventId(e.lastEventId);
        onMessage(e.data);
      };

      es.onerror = () => {
        if (!mountedRef.current) return;
        setConnected(false);
        es.close();
        const delay = Math.min(backoffRef.current, 30000);
        backoffRef.current = delay * 2;
        setTimeout(connect, delay);
      };
    }

    connect();

    return () => {
      mountedRef.current = false;
      esRef.current?.close();
    };
    // onMessage intentionally omitted — callers should memoize it
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [url]);

  return { connected, lastEventId };
}
