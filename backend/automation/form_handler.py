import asyncio
import html
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from playwright.async_api import TimeoutError as PlaywrightTimeoutError
from sqlalchemy.orm import Session

from automation.browser_manager import new_context, shutdown_browser
from config.settings import settings
from models.extracted_field import ExtractedField
from models.workflow import Workflow
from models.workflow_log import WorkflowLog
from services.workflow_service import WorkflowService


@dataclass(frozen=True)
class AutomationResult:
    screenshot_path: str
    fields_filled: int
    success: bool
    message: str


FIELD_SELECTORS: dict[str, str] = {
    "name": "#full_name",
    "mother_name": "#mother_name",
    "father_name": "#father_name",
    "dob": "#date_of_birth",
    "aadhaar_number": "#aadhaar_number",
    "pan_number": "#pan_number",
    "roll_number": "#roll_number",
    "school_name": "#school_name",
    "board_name": "#board_name",
    "passing_year": "#passing_year",
    "percentage": "#percentage",
    "result": "#result",
    "registration_number": "#registration_number",
    "address": "#address",
}


def run_form_automation(db: Session, workflow_id: uuid.UUID) -> AutomationResult:
    async def _run() -> AutomationResult:
        try:
            return await FormHandler(db).fill_workflow_form(workflow_id)
        finally:
            await shutdown_browser()

    return asyncio.run(_run())


class FormHandler:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workflow_service = WorkflowService(db)

    async def fill_workflow_form(self, workflow_id: uuid.UUID) -> AutomationResult:
        workflow = self.workflow_service.get_workflow(workflow_id)
        values = self._collect_values(workflow_id)
        screenshot_path = self._screenshot_path(workflow_id)

        context = await new_context()
        page = await context.new_page()
        fields_filled = 0
        try:
            await page.set_content(self._form_html(workflow, values), wait_until="domcontentloaded")
            for field, selector in FIELD_SELECTORS.items():
                value = values.get(field)
                if value in (None, ""):
                    continue
                locator = page.locator(selector)
                await locator.fill("", timeout=3000)
                await locator.type(str(value), delay=50, timeout=5000)
                fields_filled += 1

            await page.screenshot(path=screenshot_path, full_page=True)
            relative_path = self._relative_upload_path(screenshot_path)
            workflow.automation_result_path = relative_path
            self.db.flush()
            return AutomationResult(
                screenshot_path=relative_path,
                fields_filled=fields_filled,
                success=True,
                message=f"Filled {fields_filled} field(s) and captured screenshot.",
            )
        except PlaywrightTimeoutError as exc:
            await page.screenshot(path=screenshot_path, full_page=True)
            relative_path = self._relative_upload_path(screenshot_path)
            workflow.automation_result_path = relative_path
            self.db.add(
                WorkflowLog(
                    workflow_id=workflow_id,
                    level="error",
                    message=f"Playwright timeout during form automation: {exc}",
                    metadata_={"screenshot_path": relative_path},
                )
            )
            self.db.flush()
            return AutomationResult(
                screenshot_path=relative_path,
                fields_filled=fields_filled,
                success=False,
                message="Playwright timed out; failure screenshot captured.",
            )
        finally:
            await context.close()

    def _collect_values(self, workflow_id: uuid.UUID) -> dict[str, str]:
        rows = (
            self.db.query(ExtractedField)
            .filter(ExtractedField.workflow_id == workflow_id)
            .order_by(ExtractedField.created_at)
            .all()
        )
        merged: dict[str, str] = {}
        for row in rows:
            for key, value in row.fields.items():
                if key in FIELD_SELECTORS and value not in (None, ""):
                    merged.setdefault(key, str(value))
        return merged

    def _screenshot_path(self, workflow_id: uuid.UUID) -> Path:
        directory = settings.upload_path / str(workflow_id)
        directory.mkdir(parents=True, exist_ok=True)
        return directory / "automation_result.png"

    def _relative_upload_path(self, path: Path) -> str:
        return path.relative_to(settings.upload_path).as_posix()

    def _form_html(self, workflow: Workflow, values: dict[str, Any]) -> str:
        status = html.escape(workflow.status)
        confidence = "" if workflow.confidence_score is None else str(workflow.confidence_score)
        preview = html.escape(", ".join(sorted(values)) or "No extracted fields available")
        return f"""
<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <title>GhostWorker Form Automation</title>
    <style>
      body {{ margin: 0; background: #0b0d12; color: #e5e7eb; font-family: Arial, sans-serif; }}
      main {{ width: 880px; margin: 40px auto; padding: 32px; background: #11131a; border: 1px solid #262a36; border-radius: 8px; }}
      h1 {{ margin: 0 0 6px; font-size: 28px; }}
      p {{ color: #9ca3af; margin: 0 0 24px; }}
      .meta {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-bottom: 24px; }}
      .box {{ border: 1px solid #2b3140; border-radius: 6px; padding: 12px; background: #0d1017; }}
      label {{ display: block; margin: 14px 0 6px; color: #a5b4fc; font-size: 13px; }}
      input, textarea {{ width: 100%; box-sizing: border-box; background: #07080c; color: #f8fafc; border: 1px solid #303747; border-radius: 6px; padding: 11px 12px; font-size: 15px; }}
      textarea {{ height: 96px; resize: none; }}
      button {{ margin-top: 22px; padding: 12px 18px; border: 0; border-radius: 6px; background: #06b6d4; color: #001018; font-weight: 700; }}
    </style>
  </head>
  <body>
    <main>
      <h1>GhostWorker verification form</h1>
      <p>Headless Playwright fill proof for workflow {workflow.id}</p>
      <section class="meta">
        <div class="box">Status<br><strong>{status}</strong></div>
        <div class="box">Confidence<br><strong>{html.escape(confidence or "pending")}</strong></div>
        <div class="box">Mapped fields<br><strong>{preview}</strong></div>
      </section>
      <form>
        <label for="full_name">Full name</label>
        <input id="full_name" autocomplete="off" />
        <label for="mother_name">Mother's name</label>
        <input id="mother_name" autocomplete="off" />
        <label for="father_name">Father's / guardian's name</label>
        <input id="father_name" autocomplete="off" />
        <label for="date_of_birth">Date of birth</label>
        <input id="date_of_birth" autocomplete="off" />
        <label for="aadhaar_number">Aadhaar number</label>
        <input id="aadhaar_number" autocomplete="off" />
        <label for="pan_number">PAN number</label>
        <input id="pan_number" autocomplete="off" />
        <label for="roll_number">10th roll number</label>
        <input id="roll_number" autocomplete="off" />
        <label for="school_name">School name</label>
        <input id="school_name" autocomplete="off" />
        <label for="board_name">Board</label>
        <input id="board_name" autocomplete="off" />
        <label for="passing_year">Passing year</label>
        <input id="passing_year" autocomplete="off" />
        <label for="percentage">Percentage</label>
        <input id="percentage" autocomplete="off" />
        <label for="registration_number">Registration number</label>
        <input id="registration_number" autocomplete="off" />
        <label for="result">Result</label>
        <input id="result" autocomplete="off" />
        <label for="address">Address</label>
        <textarea id="address"></textarea>
        <button type="button">Submit verification</button>
      </form>
    </main>
  </body>
</html>
"""
