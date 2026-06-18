"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiError, fetchSDKSessions, fetchSDKTimeline, initSDKSession, sendSDKEvent } from "@/lib/api";
import type { SDKDecision, SDKSession, SDKTimelineEvent } from "@/lib/types";
import { useRealtimeEvents } from "@/hooks/useRealtimeEvents";
import { DecisionPanel } from "@/components/dashboard/DecisionPanel";
import { DocumentIntelligence } from "@/components/dashboard/DocumentIntelligence";
import { LiveSessions } from "@/components/dashboard/LiveSessions";
import { SessionTimeline } from "@/components/dashboard/SessionTimeline";
import { SiteSwitcher } from "@/components/dashboard/SiteSwitcher";
import { WorkflowFunnel } from "@/components/dashboard/WorkflowFunnel";

const SITES = [
  {
    id: "university",
    label: "University Demo Site",
    companyId: "demo_university",
    workflowType: "university_admission",
    page: "https://demo.university/admission/verification",
  },
  {
    id: "kyc",
    label: "KYC Demo Site",
    companyId: "demo_kyc",
    workflowType: "hr_kyc_onboarding",
    page: "https://demo.hr/onboarding/identity",
  },
];

export function DashboardClient() {
  const [activeSite, setActiveSite] = useState(SITES[0]);
  const [sessions, setSessions] = useState<SDKSession[]>([]);
  const [selectedSessionId, setSelectedSessionId] = useState("");
  const [timeline, setTimeline] = useState<SDKTimelineEvent[]>([]);
  const [decision, setDecision] = useState<SDKDecision | null>(null);
  const [error, setError] = useState("");
  const [isSeeding, setIsSeeding] = useState(false);

  const appendRealtimeEvent = useCallback((event: SDKTimelineEvent) => {
    setTimeline((current) => {
      if (current.some((item) => item.id === event.id)) return current;
      return [...current, event].slice(-50);
    });
  }, []);

  useRealtimeEvents(selectedSessionId, appendRealtimeEvent);

  const selectedSession = useMemo(
    () => sessions.find((session) => session.session_id === selectedSessionId) ?? sessions[0] ?? null,
    [selectedSessionId, sessions]
  );

  const selectSite = useCallback((site: (typeof SITES)[number]) => {
    setActiveSite(site);
    setSelectedSessionId("");
    setDecision(null);
    setTimeline([]);
  }, []);

  useEffect(() => {
    let cancelled = false;

    const load = async () => {
      try {
        const result = await fetchSDKSessions(activeSite.companyId);
        if (cancelled) return;
        setSessions(result.sessions);
        setError("");
        setSelectedSessionId((current) => current || result.sessions[0]?.session_id || "");
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Unable to load SDK sessions.");
        }
      }
    };

    const timer = window.setInterval(load, 5000);
    void load();
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [activeSite.companyId]);

  useEffect(() => {
    if (!selectedSessionId) return;
    let cancelled = false;

    const load = async () => {
      try {
        const result = await fetchSDKTimeline(selectedSessionId);
        if (!cancelled) setTimeline(result.events);
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof ApiError ? err.message : "Unable to load SDK timeline.");
        }
      }
    };

    const timer = window.setInterval(load, 3000);
    void load();
    return () => {
      cancelled = true;
      window.clearInterval(timer);
    };
  }, [selectedSessionId]);

  const refresh = useCallback(async (sessionId?: string) => {
    const result = await fetchSDKSessions(activeSite.companyId);
    setSessions(result.sessions);
    if (sessionId) {
      const timelineResult = await fetchSDKTimeline(sessionId);
      setTimeline(timelineResult.events);
    }
  }, [activeSite.companyId]);

  const seedDemoSession = useCallback(async () => {
    setIsSeeding(true);
    try {
      const session = await initSDKSession({
        api_key: "demo_client_key",
        company_id: activeSite.companyId,
        workflow_type: activeSite.workflowType,
        current_page: activeSite.page,
        context: {
          form_completion: 35,
          uploaded_docs: ["aadhaar"],
          stuck_duration: 12,
        },
      });
      setSelectedSessionId(session.session_id);
      setDecision(session.decision);
      const uploadEvent = await sendSDKEvent({
        session_id: session.session_id,
        event_type: "document_uploaded",
        metadata: {
          uploaded_docs: ["aadhaar", "pan", "matric_certificate"],
          extracted_fields: demoFields(activeSite.id),
          form_completion: 58,
        },
      });
      setDecision(uploadEvent.decision);
      const validatedEvent = await sendSDKEvent({
        session_id: session.session_id,
        event_type: "validation_completed",
        metadata: {
          validated: true,
          form_completion: 76,
          extracted_fields: demoFields(activeSite.id),
        },
      });
      setDecision(validatedEvent.decision);
      await refresh(session.session_id);
      setError("");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to create demo SDK session.");
    } finally {
      setIsSeeding(false);
    }
  }, [activeSite, refresh]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 rounded-xl border border-white/[0.08] bg-zinc-950/70 p-5 shadow-2xl shadow-black/30 lg:flex-row lg:items-center lg:justify-between">
        <SiteSwitcher sites={SITES} activeSite={activeSite} onChange={selectSite} />
        <button
          type="button"
          onClick={seedDemoSession}
          disabled={isSeeding}
          className="rounded-lg bg-cyan-300 px-4 py-2 text-sm font-semibold text-zinc-950 transition hover:bg-cyan-200 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {isSeeding ? "Streaming..." : "Simulate SDK run"}
        </button>
      </div>

      {error ? (
        <div className="rounded-xl border border-amber-400/20 bg-amber-400/10 p-4 text-sm text-amber-100">
          {error}
        </div>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-12">
        <div className="space-y-6 xl:col-span-4">
          <LiveSessions
            sessions={sessions}
            selectedSessionId={selectedSession?.session_id ?? ""}
            onSelect={(sessionId) => {
              setSelectedSessionId(sessionId);
              setTimeline([]);
            }}
          />
          <WorkflowFunnel session={selectedSession} />
        </div>
        <div className="space-y-6 xl:col-span-5">
          <SessionTimeline events={timeline} />
          <DocumentIntelligence session={selectedSession} />
        </div>
        <div className="space-y-6 xl:col-span-3">
          <DecisionPanel decision={decision} />
        </div>
      </div>
    </div>
  );
}

function demoFields(siteId: string): Record<string, unknown> {
  if (siteId === "kyc") {
    return {
      name: "Sasmit Yadav",
      dob: "2008-03-15",
      pan_number: "ABCDE1234F",
      aadhaar_number: "XXXX XXXX 1234",
      school_name: "Yaduvanshi Shiksha Niketan",
    };
  }
  return {
    name: "Sasmit Yadav",
    dob: "2008-03-15",
    board_name: "Central Board of Secondary Education",
    passing_year: "2022",
    marks: "471/500",
  };
}


