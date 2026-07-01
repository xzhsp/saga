import json
import sqlite3
import uuid
from pathlib import Path

from agent_service.models.content_package import ContentPackage


class Repository:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)

    def _connect(self) -> sqlite3.Connection:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        return sqlite3.connect(self.db_path)

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                create table if not exists tasks (
                    task_id text primary key,
                    input_type text not null,
                    content text not null,
                    title_hint text,
                    source_url text,
                    status text not null,
                    content_package_json text,
                    content_package_title text
                )
                """
            )
            conn.execute(
                """
                create table if not exists task_runs (
                    run_id text primary key,
                    task_id text not null,
                    status text not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists steps (
                    step_id text primary key,
                    run_id text not null,
                    step_name text not null,
                    step_order integer not null,
                    status text not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists action_events (
                    action_event_id text primary key,
                    run_id text not null,
                    step_id text not null,
                    action_name text not null,
                    status text not null,
                    details text
                )
                """
            )
            conn.execute(
                """
                create table if not exists observations (
                    observation_id text primary key,
                    run_id text not null,
                    step_id text not null,
                    page_state text not null,
                    page_url text,
                    screenshot_path text,
                    ocr_text text not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists verifications (
                    verification_id text primary key,
                    run_id text not null,
                    step_id text not null,
                    status text not null,
                    reason text not null,
                    retryable integer not null
                )
                """
            )
            conn.execute(
                """
                create table if not exists image_assets (
                    asset_id text primary key,
                    task_id text not null,
                    role text not null,
                    source text not null,
                    path text not null,
                    source_url text,
                    content_hash text,
                    mime_type text
                )
                """
            )

    def create_task(
        self,
        input_type: str,
        content: str,
        title_hint: str | None,
        source_url: str | None,
    ) -> dict:
        task_id = f"task_{uuid.uuid4().hex[:8]}"
        row = {
            "task_id": task_id,
            "input_type": input_type,
            "content": content,
            "title_hint": title_hint,
            "source_url": source_url,
            "status": "created",
        }
        with self._connect() as conn:
            conn.execute(
                """
                insert into tasks (task_id, input_type, content, title_hint, source_url, status)
                values (?, ?, ?, ?, ?, ?)
                """,
                (task_id, input_type, content, title_hint, source_url, "created"),
            )
        return row

    def get_task(self, task_id: str) -> dict | None:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("select * from tasks where task_id = ?", (task_id,)).fetchone()
        return dict(row) if row else None

    def list_tasks(self, limit: int = 50) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select task_id, input_type, title_hint, content_package_title, status from tasks order by rowid desc limit ?",
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def list_task_runs(self, task_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from task_runs where task_id = ? order by rowid asc",
                (task_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_content_package(self, task_id: str, package: ContentPackage) -> None:
        with self._connect() as conn:
            conn.execute(
                "update tasks set content_package_json = ?, content_package_title = ? where task_id = ?",
                (package.model_dump_json(), package.title, task_id),
            )

    def update_task_status(self, task_id: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute("update tasks set status = ? where task_id = ?", (status, task_id))

    def create_task_run(self, task_id: str) -> dict:
        run_id = f"run_{uuid.uuid4().hex[:8]}"
        row = {
            "run_id": run_id,
            "task_id": task_id,
            "status": "created",
        }
        with self._connect() as conn:
            conn.execute(
                "insert into task_runs (run_id, task_id, status) values (?, ?, ?)",
                (run_id, task_id, "created"),
            )
        return row

    def get_task_run(self, run_id: str) -> dict | None:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("select * from task_runs where run_id = ?", (run_id,)).fetchone()
        return dict(row) if row else None

    def update_run_status(self, run_id: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute("update task_runs set status = ? where run_id = ?", (status, run_id))

    def create_step(self, run_id: str, step_name: str, step_order: int) -> dict:
        step_id = f"step_{uuid.uuid4().hex[:8]}"
        row = {
            "step_id": step_id,
            "run_id": run_id,
            "step_name": step_name,
            "step_order": step_order,
            "status": "pending",
        }
        with self._connect() as conn:
            conn.execute(
                """
                insert into steps (step_id, run_id, step_name, step_order, status)
                values (?, ?, ?, ?, ?)
                """,
                (step_id, run_id, step_name, step_order, "pending"),
            )
        return row

    def list_steps(self, run_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from steps where run_id = ? order by step_order asc",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def update_step_status(self, step_id: str, status: str) -> None:
        with self._connect() as conn:
            conn.execute("update steps set status = ? where step_id = ?", (status, step_id))

    def create_action_event(
        self,
        run_id: str,
        step_id: str,
        action_name: str,
        status: str,
        details: dict | None = None,
    ) -> dict:
        action_event_id = f"action_{uuid.uuid4().hex[:8]}"
        details_json = json.dumps(details) if details is not None else None
        row = {
            "action_event_id": action_event_id,
            "run_id": run_id,
            "step_id": step_id,
            "action_name": action_name,
            "status": status,
            "details": details,
        }
        with self._connect() as conn:
            conn.execute(
                """
                insert into action_events (
                    action_event_id, run_id, step_id, action_name, status, details
                ) values (?, ?, ?, ?, ?, ?)
                """,
                (action_event_id, run_id, step_id, action_name, status, details_json),
            )
        return row

    def list_action_events(self, run_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from action_events where run_id = ? order by rowid asc",
                (run_id,),
            ).fetchall()
        result = []
        for row in rows:
            record = dict(row)
            raw_details = record.get("details")
            record["details"] = json.loads(raw_details) if raw_details else None
            result.append(record)
        return result

    def create_observation(
        self,
        run_id: str,
        step_id: str,
        page_state: str,
        page_url: str | None,
        screenshot_path: str | None,
        ocr_text: str,
    ) -> dict:
        observation_id = f"obs_{uuid.uuid4().hex[:8]}"
        row = {
            "observation_id": observation_id,
            "run_id": run_id,
            "step_id": step_id,
            "page_state": page_state,
            "page_url": page_url,
            "screenshot_path": screenshot_path,
            "ocr_text": ocr_text,
        }
        with self._connect() as conn:
            conn.execute(
                """
                insert into observations (
                    observation_id, run_id, step_id, page_state, page_url, screenshot_path, ocr_text
                ) values (?, ?, ?, ?, ?, ?, ?)
                """,
                (observation_id, run_id, step_id, page_state, page_url, screenshot_path, ocr_text),
            )
        return row

    def list_observations(self, run_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from observations where run_id = ?",
                (run_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def create_verification(
        self,
        run_id: str,
        step_id: str,
        status: str,
        reason: str,
        retryable: bool,
    ) -> dict:
        verification_id = f"ver_{uuid.uuid4().hex[:8]}"
        row = {
            "verification_id": verification_id,
            "run_id": run_id,
            "step_id": step_id,
            "status": status,
            "reason": reason,
            "retryable": retryable,
        }
        with self._connect() as conn:
            conn.execute(
                """
                insert into verifications (
                    verification_id, run_id, step_id, status, reason, retryable
                ) values (?, ?, ?, ?, ?, ?)
                """,
                (
                    verification_id,
                    run_id,
                    step_id,
                    status,
                    reason,
                    1 if retryable else 0,
                ),
            )
        return row

    def list_verifications(self, run_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from verifications where run_id = ? order by rowid asc",
                (run_id,),
            ).fetchall()
        result = []
        for row in rows:
            record = dict(row)
            record["retryable"] = bool(record["retryable"])
            result.append(record)
        return result

    def save_image_assets(self, task_id: str, assets: list[dict]) -> None:
        if not assets:
            return
        with self._connect() as conn:
            for asset in assets:
                conn.execute(
                    """
                    insert or replace into image_assets (
                        asset_id, task_id, role, source, path,
                        source_url, content_hash, mime_type
                    ) values (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        asset["asset_id"],
                        task_id,
                        asset.get("role", "body"),
                        asset.get("source", "user_supplied"),
                        asset["path"],
                        asset.get("source_url"),
                        asset.get("content_hash"),
                        asset.get("mime_type"),
                    ),
                )

    def list_image_assets(self, task_id: str) -> list[dict]:
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "select * from image_assets where task_id = ? order by rowid asc",
                (task_id,),
            ).fetchall()
        return [dict(row) for row in rows]

    def delete_task(self, task_id: str) -> dict:
        """Delete a task and every child row it owns.

        The schema does not use FK cascades (SQLite requires an explicit
        pragma to honour them) so we do the cascade manually. Returns the
        list of deleted run_ids so callers can clean up artifact dirs on
        disk.
        """
        with self._connect() as conn:
            conn.row_factory = sqlite3.Row
            existing = conn.execute(
                "select task_id from tasks where task_id = ?", (task_id,)
            ).fetchone()
            if existing is None:
                return {"deleted": False, "run_ids": []}
            run_rows = conn.execute(
                "select run_id from task_runs where task_id = ?", (task_id,)
            ).fetchall()
            run_ids = [row["run_id"] for row in run_rows]
            if run_ids:
                placeholders = ",".join("?" * len(run_ids))
                conn.execute(
                    f"delete from verifications where run_id in ({placeholders})",
                    run_ids,
                )
                conn.execute(
                    f"delete from observations where run_id in ({placeholders})",
                    run_ids,
                )
                conn.execute(
                    f"delete from action_events where run_id in ({placeholders})",
                    run_ids,
                )
                conn.execute(
                    f"delete from steps where run_id in ({placeholders})", run_ids
                )
                conn.execute(
                    f"delete from task_runs where run_id in ({placeholders})",
                    run_ids,
                )
            conn.execute(
                "delete from image_assets where task_id = ?", (task_id,)
            )
            conn.execute("delete from tasks where task_id = ?", (task_id,))
        return {"deleted": True, "run_ids": run_ids}
