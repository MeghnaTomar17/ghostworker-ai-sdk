import uuid
from datetime import datetime

from sqlalchemy.orm import Session

from models.agent_activity import AgentActivity
from models.workflow_log import WorkflowLog
from schemas.workflow import WorkflowLogEntry, WorkflowLogsResponse
from services.workflow_service import WorkflowService


class AgentLogService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workflow_service = WorkflowService(db)

    def get_logs(self, workflow_id: uuid.UUID) -> WorkflowLogsResponse:
        self.workflow_service.get_workflow(workflow_id)

        workflow_logs = (
            self.db.query(WorkflowLog)
            .filter(WorkflowLog.workflow_id == workflow_id)
            .order_by(WorkflowLog.created_at.desc())
            .all()
        )
        agent_rows = (
            self.db.query(AgentActivity)
            .filter(AgentActivity.workflow_id == workflow_id)
            .order_by(AgentActivity.created_at.desc())
            .all()
        )

        entries: list[tuple[datetime, WorkflowLogEntry]] = []

        for row in workflow_logs:
            entries.append(
                (
                    row.created_at,
                    WorkflowLogEntry(
                        id=row.id,
                        source="workflow_log",
                        level=row.level,
                        message=row.message,
                        metadata=row.metadata_,
                        created_at=row.created_at,
                    ),
                )
            )

        for row in agent_rows:
            entries.append(
                (
                    row.created_at,
                    WorkflowLogEntry(
                        id=row.id,
                        source="agent_activity",
                        agent_name=row.agent_name,
                        status=row.status,
                        input_summary=row.input_summary,
                        output_summary=row.output_summary,
                        error=row.error,
                        duration_ms=row.duration_ms,
                        created_at=row.created_at,
                    ),
                )
            )

        entries.sort(key=lambda item: item[0], reverse=True)

        return WorkflowLogsResponse(
            workflow_id=workflow_id,
            entries=[entry for _, entry in entries],
        )

    def start_agent(
        self,
        workflow_id: uuid.UUID,
        *,
        agent_name: str,
        input_summary: str,
    ) -> AgentActivity:
        activity = AgentActivity(
            workflow_id=workflow_id,
            agent_name=agent_name,
            status="started",
            input_summary=input_summary,
        )
        self.db.add(activity)
        self.db.add(
            WorkflowLog(
                workflow_id=workflow_id,
                level="info",
                message=f"{agent_name} started.",
                metadata_={"agent": agent_name},
            )
        )
        self.db.flush()
        return activity

    def complete_agent(
        self,
        activity: AgentActivity,
        *,
        output_summary: str,
        duration_ms: int,
    ) -> None:
        activity.status = "completed"
        activity.output_summary = output_summary
        activity.duration_ms = duration_ms
        self.db.add(
            WorkflowLog(
                workflow_id=activity.workflow_id,
                level="info",
                message=f"{activity.agent_name} completed.",
                metadata_={
                    "agent": activity.agent_name,
                    "duration_ms": duration_ms,
                },
            )
        )
        self.db.flush()

    def fail_agent(
        self,
        activity: AgentActivity,
        *,
        error: str,
        duration_ms: int,
    ) -> None:
        activity.status = "failed"
        activity.error = error
        activity.duration_ms = duration_ms
        self.db.add(
            WorkflowLog(
                workflow_id=activity.workflow_id,
                level="error",
                message=f"{activity.agent_name} failed: {error}",
                metadata_={
                    "agent": activity.agent_name,
                    "duration_ms": duration_ms,
                },
            )
        )
        self.db.flush()
