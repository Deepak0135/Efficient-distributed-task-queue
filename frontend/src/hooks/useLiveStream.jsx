

import { useCallback, useEffect, useRef, useState } from "react";
import { wsUrl } from "../lib/api";

// Maintains a resilient WebSocket connection to the live-stream endpoint.
// Consumes both full "snapshot" frames and incremental "event" frames.
export function useLiveStream({ onEvent } = {}) {
  const [snapshot, setSnapshot] = useState(null);
  const [connected, setConnected] = useState(false);
  const wsRef = useRef(null);
  const retryRef = useRef(0);
  const eventCbRef = useRef(onEvent);
  eventCbRef.current = onEvent;

  const connect = useCallback(() => {
    let closed = false;
    let ws;
    try {
      ws = new WebSocket(wsUrl());
    } catch {
      return () => {};
    }
    wsRef.current = ws;

    ws.onopen = () => {
      retryRef.current = 0;
      setConnected(true);
    };

    ws.onmessage = (msg) => {
      let frame;
      try {
        frame = JSON.parse(msg.data);
      } catch {
        return;
      }
      if (frame.kind === "snapshot") {
        setSnapshot(frame.data);
      } else if (frame.kind === "event") {
        eventCbRef.current?.(frame);
      }
    };

    ws.onclose = () => {
      setConnected(false);
      if (closed) return;
      const delay = Math.min(5000, 500 * 2 ** retryRef.current);
      retryRef.current += 1;
      setTimeout(() => connect(), delay);
    };

    ws.onerror = () => ws.close();

    return () => {
      closed = true;
      ws.close();
    };
  }, []);

  useEffect(() => {
    const cleanup = connect();
    return cleanup;
  }, [connect]);

  return { snapshot, connected };
}
