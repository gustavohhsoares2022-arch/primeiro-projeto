import tempfile
import unittest
from pathlib import Path

from database import TaskStore


class TaskStoreTests(unittest.TestCase):
    def setUp(self):
        # Cada teste recebe um banco temporário, separado dos dados reais.
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        self.store = TaskStore(self.path)

    def test_persists_across_store_instances(self):
        task_id = self.store.add("  Estudar Python  ", "Fazer exercícios", "Alta")
        (task,) = TaskStore(self.path).list_tasks()
        self.assertEqual(
            dict(task),
            {
                "id": task_id,
                "title": "Estudar Python",
                "description": "Fazer exercícios",
                "priority": "Alta",
                "completed": 0,
            },
        )

    def test_edits_and_reopens_a_completed_task(self):
        task_id = self.store.add("Revisar exercício", "", "Média")
        self.assertTrue(self.store.set_completed(task_id, True))
        self.assertTrue(self.store.edit(task_id, "Revisar lista", "Capítulo 2", "Baixa"))
        (task,) = self.store.list_tasks()
        self.assertEqual(task["title"], "Revisar lista")
        self.assertEqual(task["description"], "Capítulo 2")
        self.assertEqual(task["priority"], "Baixa")
        self.assertEqual(task["completed"], 1)
        self.assertTrue(self.store.set_completed(task_id, False))
        self.assertEqual(self.store.list_tasks()[0]["completed"], 0)

    def test_deletes_only_the_selected_task(self):
        keep_id = self.store.add("Manter tarefa", "", "Baixa")
        remove_id = self.store.add("Remover tarefa", "", "Média")
        self.assertTrue(self.store.delete(remove_id))
        self.assertFalse(self.store.delete(remove_id))
        self.assertEqual([task["id"] for task in self.store.list_tasks()], [keep_id])

    def test_rejects_blank_title_and_invalid_priority(self):
        with self.assertRaisesRegex(ValueError, "título"):
            self.store.add("   ", "", "Alta")
        with self.assertRaisesRegex(ValueError, "prioridade"):
            self.store.add("Tarefa", "", "Urgente")
        self.assertEqual(self.store.list_tasks(), [])

    def test_sorts_by_status_then_priority(self):
        completed = self.store.add("Concluída", "", "Alta")
        low = self.store.add("Prioridade baixa", "", "Baixa")
        high = self.store.add("Prioridade alta", "", "Alta")
        self.store.set_completed(completed, True)
        self.assertEqual(
            [task["id"] for task in self.store.list_tasks()], [high, low, completed]
        )
