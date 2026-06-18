"use client";

import { useCallback, useState } from "react";

/**
 * WebSocket + REST workflow state — full implementation in Phase 8–9.
 */
export function useWorkflow() {
  const [status, setStatus] = useState<string>("idle");
  const [events, setEvents] = useState<unknown[]>([]);
  const [confidence, setConfidence] = useState<number | null>(null);
  const [agentStatuses, setAgentStatuses] = useState<Record<string, string>>({});

  const reset = useCallback(() => {
    setStatus("idle");
    setEvents([]);
    setConfidence(null);
    setAgentStatuses({});
  }, []);

  return {
    status,
    events,
    confidence,
    agentStatuses,
    setStatus,
    setEvents,
    setConfidence,
    setAgentStatuses,
    reset,
  };
}
