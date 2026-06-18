import asyncio
import uuid

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy import asc

from database.session import SessionLocal
from models.sdk_event import SDKEvent
from models.sdk_session import SDKSession

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/{workflow_id}")
async def workflow_websocket(websocket: WebSocket, workflow_id: str):
    await websocket.accept()
    await websocket.send_json(
        {
            "type": "connected",
            "workflow_id": workflow_id,
            "message": "Workflow WebSocket connected.",
        }
    )
    await websocket.close()


@router.websocket("/sdk/ws/{session_id}")
async def sdk_session_websocket(websocket: WebSocket, session_id: str):
    await websocket.accept()
    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        await websocket.send_json({"type": "error", "message": "Invalid SDK session id."})
        await websocket.close(code=1008)
        return

    last_event_id: uuid.UUID | None = None
    await websocket.send_json({"type": "connected", "session_id": session_id})

    try:
        while True:
            with SessionLocal() as db:
                session_exists = db.get(SDKSession, session_uuid) is not None
                if not session_exists:
                    await websocket.send_json({"type": "error", "message": "SDK session not found."})
                    await websocket.close(code=1008)
                    return

                query = db.query(SDKEvent).filter(SDKEvent.session_id == session_uuid)
                if last_event_id is not None:
                    last_seen = db.get(SDKEvent, last_event_id)
                    if last_seen is not None:
                        query = query.filter(SDKEvent.created_at > last_seen.created_at)
                events = query.order_by(asc(SDKEvent.created_at)).limit(25).all()
                for event in events:
                    last_event_id = event.id
                    await websocket.send_json(
                        {
                            "type": "sdk_event",
                            "session_id": session_id,
                            "event": {
                                "id": str(event.id),
                                "event_type": event.event_type,
                                "metadata": event.metadata_ or {},
                                "created_at": event.created_at.isoformat(),
                            },
                        }
                    )
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
