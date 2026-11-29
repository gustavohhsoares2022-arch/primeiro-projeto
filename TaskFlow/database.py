"""Operações de leitura e escrita no banco local do TaskFlow."""

import sqlite3
from contextlib import contextmanager
from pathlib import Path

PRIORITIES = ("Baixa", "Média", "Alta")


class TaskStore:
    """Agrupa operações que usam o mesmo arquivo SQLite."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS tasks (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
                    description TEXT NOT NULL DEFAULT '',
                    priority TEXT NOT NULL CHECK (priority IN ('Baixa', 'Média', 'Alta')),
                    completed INTEGER NOT NULL DEFAULT 0 CHECK (completed IN (0, 1))
                )
            """)

    @contextmanager
    def _connect(self):
        # Cada operação abre sua própria conexão. O bloco "with connection"
        # confirma a transação no sucesso e desfaz as alterações em caso de erro.
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    @staticmethod
    def _validate(title: str, priority: str) -> str:
        title = title.strip()
        if not title:
            raise ValueError("Informe um título para a tarefa.")
        if priority not in PRIORITIES:
            raise ValueError("Selecione uma prioridade válida.")
        return title

    def add(self, title: str, description: str, priority: str) -> int:
        title = self._validate(title, priority)
        with self._connect() as connection:
            # Os placeholders separam os valores do texto do comando SQL.
            cursor = connection.execute(
                "INSERT INTO tasks (title, description, priority) VALUES (?, ?, ?)",
                (title, description.strip(), priority),
            )
            return cursor.lastrowid

    def edit(self, task_id: int, title: str, description: str, priority: str) -> bool:
        title = self._validate(title, priority)
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET title = ?, description = ?, priority = ? WHERE id = ?",
                (title, description.strip(), priority, task_id),
            )
            return cursor.rowcount == 1

    def set_completed(self, task_id: int, completed: bool) -> bool:
        with self._connect() as connection:
            cursor = connection.execute(
                "UPDATE tasks SET completed = ? WHERE id = ?",
                (int(completed), task_id),
            )
            return cursor.rowcount == 1

    def delete(self, task_id: int) -> bool:
        with self._connect() as connection:
            cursor = connection.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
            return cursor.rowcount == 1

    def list_tasks(self) -> list[sqlite3.Row]:
        # Pendências aparecem primeiro. Dentro de cada grupo, alta prioridade vem antes.
        with self._connect() as connection:
            return connection.execute("""
                SELECT id, title, description, priority, completed
                FROM tasks
                ORDER BY completed,
                         CASE priority WHEN 'Alta' THEN 0 WHEN 'Média' THEN 1 ELSE 2 END,
                         id DESC
            """).fetchall()
