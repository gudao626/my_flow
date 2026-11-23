import json
import unittest

from app.review_report import ReviewRequest, validate_review
from app.llm import ModelResponseError
from pydantic import ValidationError


class ReviewReportTests(unittest.TestCase):
    def setUp(self):
        self.context = {"files": {"items": [{"filename": "app.py", "patch": "+eval(user_input)"}]}}
        self.review = {"summary": "发现需要检查的调用", "findings": [{
            "severity": "high", "filename": "app.py", "title": "检查动态执行输入",
            "explanation": "需要核实输入是否可信", "evidence": "eval(user_input)",
            "suggestion": "避免执行不可信字符串",
        }]}

    def test_valid_reference_is_accepted(self):
        result = validate_review(json.dumps(self.review), self.context)
        self.assertEqual(result.findings[0].filename, "app.py")

    def test_invented_reference_is_rejected(self):
        self.review["findings"][0]["evidence"] = "nonexistent_code()"
        with self.assertRaises(ModelResponseError):
            validate_review(json.dumps(self.review), self.context)

    def test_invented_filename_is_rejected(self):
        self.review["findings"][0]["filename"] = "other.py"
        with self.assertRaises(ModelResponseError):
            validate_review(json.dumps(self.review), self.context)

    def test_plain_text_is_rejected(self):
        with self.assertRaises(ModelResponseError):
            validate_review("looks good", self.context)

    def test_invalid_pr_url_is_rejected(self):
        with self.assertRaises(ValidationError):
            ReviewRequest(pr_url="https://example.com/a/b/pull/1")
