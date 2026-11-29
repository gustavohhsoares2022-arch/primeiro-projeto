import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from database import TaskStore

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class TaskFlowTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "test.sqlite3"
        self.enterContext(patch.dict("os.environ", {"TASKFLOW_DB_PATH": str(self.path)}))
        self.app = AppTest.from_file(str(APP_PATH))

    def button(self, label):
        return next(button for button in self.app.button if button.label == label)

    def test_empty_dashboard(self):
        self.app.run()
        self.assertFalse(self.app.exception)
        self.assertIn("Nenhuma tarefa cadastrada", self.app.info[0].value)
        self.assertEqual(self.app.radio[0].options, ["Todas", "Pendentes", "Concluídas"])
        self.assert_completion_rate(0)

    def assert_completion_rate(self, expected):
        html = [element.proto.body for element in self.app.get("html")]
        self.assertTrue(
            any(
                'aria-label="Taxa de conclusão"' in body and f">{expected}%" in body
                for body in html
            )
        )

    def test_filters_and_indicators_update_after_completion(self):
        store = TaskStore(self.path)
        pending = store.add("Pendente", "", "Alta")
        completed = store.add("Concluída", "", "Baixa")
        store.set_completed(completed, True)
        self.app.run()
        self.assert_completion_rate(50)
        self.app.radio[0].set_value("Pendentes").run()
        self.assertEqual(self.button("Concluir").key, f"complete-{pending}")
        self.assertFalse(any(button.label == "Reabrir" for button in self.app.button))
        self.button("Concluir").click().run()
        self.assertFalse(self.app.exception)
        self.assert_completion_rate(100)
        self.assertIn("Nenhuma tarefa com este status", self.app.info[0].value)
        self.app.radio[0].set_value("Concluídas").run()
        self.assertEqual(sum(button.label == "Reabrir" for button in self.app.button), 2)
