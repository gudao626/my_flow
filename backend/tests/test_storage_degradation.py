import sqlite3
import unittest
from unittest.mock import patch

from app.main import ChatRequest, chat


def finish(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    finally:
        coroutine.close()
    raise AssertionError("Unexpected suspension")


class StorageDegradationTests(unittest.TestCase):
    def test_storage_failure_preserves_answer_without_rerunning_agent(self):
        calls = []

        async def invoke(state):
            calls.append(state)
            return {"reply": "已生成的回答", "model_calls": 1, "finish_reason": "completed"}

        async def save(function, summary):
            raise sqlite3.OperationalError("database is locked")

        with patch("app.main.chat_graph.ainvoke", new=invoke), patch("app.main.run_in_threadpool", new=save):
            with self.assertLogs("app.main", level="WARNING"):
                response = finish(chat(ChatRequest(message="你好")))
        self.assertEqual(response.reply, "已生成的回答")
        self.assertFalse(response.execution_saved)
        self.assertTrue(response.warnings)
        self.assertEqual(len(calls), 1)

    def test_successful_storage_is_explicitly_confirmed(self):
        async def invoke(state):
            return {"reply": "回答", "model_calls": 1, "finish_reason": "completed"}

        async def save(function, summary):
            return None

        with patch("app.main.chat_graph.ainvoke", new=invoke), patch("app.main.run_in_threadpool", new=save):
            response = finish(chat(ChatRequest(message="你好")))
        self.assertTrue(response.execution_saved)
        self.assertEqual(response.warnings, [])
