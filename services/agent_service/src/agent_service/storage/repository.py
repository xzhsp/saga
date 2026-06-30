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

    def save_content_package(self, task_id: str, package: ContentPackage) -> None:
        with self._connect() as conn:
            conn.execute(
                "update tasks set content_package_json = ?, content_package_title = ? where task_id = ?",
                (package.model_dump_json(), package.title, task_id),
            )
