import json
import unittest
from unittest.mock import patch

from app.review_report import request_valid_review
from app.llm import ModelResponseError


def finish(coroutine):
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    finally:
        coroutine.close()
    raise AssertionError("Unexpected suspension")


class ReviewCorrectionTests(unittest.TestCase):
    def test_invalid_output_can_be_corrected_once(self):
        calls = []

        async def model(messages):
            calls.append(list(messages))
            return {"content": "invalid" if len(calls) == 1 else json.dumps({"summary": "证据范围内未识别问题", "findings": []})}

        with patch("app.review_report.request_completion", new=model):
            result = finish(request_valid_review([], {"files": {"items": []}}))
        self.assertEqual(result.findings, [])
        self.assertEqual(len(calls), 2)
        self.assertIn("validation failed", calls[1][-1]["content"])

    def test_persistent_invalid_output_stops_after_two_calls(self):
        calls = []

        async def model(messages):
            calls.append(1)
            return {"content": "invalid"}

        with patch("app.review_report.request_completion", new=model):
            with self.assertRaises(ModelResponseError):
                finish(request_valid_review([], {"files": {"items": []}}))
        self.assertEqual(len(calls), 2)
