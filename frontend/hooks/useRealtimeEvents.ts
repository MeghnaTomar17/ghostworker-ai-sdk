"use client";

import { useEffect } from "react";
import { API_BASE } from "@/lib/api";
import type { SDKTimelineEvent } from "@/lib/types";

export function useRealtimeEvents(
  sessionId: string,
  onEvent: (event: SDKTimelineEvent) => void
) {
  useEffect(() => {
    if (!sessionId || typeof window === "undefined") return;
    const url = `${API_BASE.replace(/^http/, "ws")}/sdk/ws/${sessionId}`;
    const socket = new WebSocket(url);

    socket.onmessage = (message) => {
      const payload = JSON.parse(message.data) as { type: string; event?: SDKTimelineEvent };
      if (payload.type === "sdk_event" && payload.event) {
        onEvent(payload.event);
      }
    };

    return () => socket.close();
  }, [sessionId, onEvent]);
}
