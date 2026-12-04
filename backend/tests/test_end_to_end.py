import json
import os
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from io import BytesIO
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

import httpx
from docx import Document
from fastapi import HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from openai import APIStatusError, APITimeoutError
from pypdf import PdfReader
from pydantic import ValidationError
from reportlab.pdfgen import canvas
from sqlalchemy import select
from sqlalchemy.exc import TimeoutError

directory = tempfile.TemporaryDirectory()
os.environ["DATABASE_URL"] = "sqlite:///" + (Path(directory.name) / "test.sqlite3").as_posix()
os.environ["QWEN_MODE"] = "local"

from app import quality
from app.db import SessionLocal, Version, engine
from app.main import app
from app.protection import AUTH_ATTEMPTS, JSON_BODY_LIMIT


def tearDownModule():
    engine.dispose()
    directory.cleanup()


class WorkflowTest(unittest.TestCase):
    def ok(self, response, status=200):
        self.assertEqual(response.status_code, status, response.text)
        return response.json() if response.content else None

    def authenticate(self, client, name):
        credentials = {"account": name, "password": "example-password-123"}
        user = self.ok(client.post("/api/auth/register", json={**credentials, "name": name}), 201)
        self.ok(client.post("/api/auth/login", json=credentials))
        return user

    def test_request_protection_and_readiness(self):
        with TestClient(app, client=("127.0.0.2", 50000)) as client:
            readiness = client.get("/api/ready")
            self.assertEqual(self.ok(readiness), {"status": "ready"})
            self.assertEqual(readiness.headers["X-Content-Type-Options"], "nosniff")
            self.assertEqual(readiness.headers["Cache-Control"], "no-store")
            with patch("sqlalchemy.orm.Session.execute", side_effect=TimeoutError):
                self.ok(client.get("/api/ready"), 503)

            login = "/api/auth/login"
            self.ok(client.post(login, json={}, headers={"Origin": "https://other.example.test"}), 403)
            self.ok(client.post("/api/projects", content=b" " * (JSON_BODY_LIMIT + 1)), 413)
            chunks = iter((b" " * JSON_BODY_LIMIT, b" "))
            self.ok(client.post("/api/projects", content=chunks, headers={"Content-Type": "application/json"}), 413)

            response = client.post(login, json={"account": "sample@example.test", "password": "test!"})
            self.ok(response, 422)
            self.assertNotIn("test!", response.text)
            for _ in range(AUTH_ATTEMPTS - 1):
                self.ok(client.post(login, json={}, headers={"Origin": "http://testserver"}), 422)
            limited = client.post(login, json={})
            self.ok(limited, 429)
            self.assertEqual(limited.headers["Retry-After"], "60")

    def test_provider_errors_have_actionable_messages(self):
        request = httpx.Request("POST", "https://provider.example.test")
        with self.assertLogs(quality.logger, level="WARNING") as logs:
            error = quality.provider_error(APIStatusError(
                "private upstream response", response=httpx.Response(401, request=request),
                body={"code": "InvalidApiKey"},
            ))
            timeout = quality.provider_error(APITimeoutError(request))
        self.assertEqual(error.status_code, 502)
        self.assertIn("地域", error.detail)
        self.assertEqual(timeout.status_code, 504)
        self.assertNotIn("private upstream response", error.detail + " ".join(logs.output))

    def test_public_registration_requires_invite_and_long_password(self):
        creds = {"account": "invite@test.local", "name": "Invite QA", "password": "long-unique-test-password"}
        invite = "synthetic-invite-for-regression-only"
        with TestClient(app, client=("127.0.0.4", 50000)) as client, patch("app.main.PUBLIC_ORIGIN", "https://testserver"):
            with patch.dict(os.environ, {"REGISTRATION_INVITE_CODE": ""}):
                self.assertEqual(self.ok(client.get("/api/health"))["registration"], "closed")
                self.ok(client.post("/api/auth/register", json=creds), 403)
            with patch.dict(os.environ, {"REGISTRATION_INVITE_CODE": invite}):
                health = client.get("/api/health")
                self.assertEqual(self.ok(health)["registration"], "invite")
                self.assertNotIn(invite, health.text)
                self.ok(client.post("/api/auth/register", json={**creds, "inviteCode": "invalid"}), 403)
                self.ok(client.post("/api/auth/register", json={**creds, "inviteCode": invite, "password": "stillshort"}), 422)
                self.ok(client.post("/api/auth/register", json={**creds, "inviteCode": invite}), 201)

    def test_cloud_daily_limit_is_shared_by_concurrent_requests(self):
        def attempt(_):
            try:
                quality.reserve_model_request()
                return "allowed"
            except HTTPException as error:
                self.assertEqual(error.status_code, 429)
                return "limited"

        with TestClient(app), patch.dict(os.environ, {"QWEN_DAILY_REQUEST_LIMIT": "2"}), patch("app.quality.now") as current:
            current.return_value = datetime(2026, 12, 3)
            with ThreadPoolExecutor(max_workers=6) as pool:
                results = list(pool.map(attempt, range(6)))
            self.assertCountEqual(results, ["allowed"] * 2 + ["limited"] * 4)
            current.return_value = datetime(2026, 12, 4)
            self.assertEqual(attempt(None), "allowed")

    def test_project_quality_workflow(self):
        with TestClient(app) as manager, TestClient(app) as tester, TestClient(app) as stranger:
            self.assertEqual(manager.get("/api/projects").status_code, 401)
            owner = self.authenticate(manager, "manager@test.local")
            member = self.authenticate(tester, "tester@test.local")
            self.authenticate(stranger, "stranger@test.local")
            project = self.ok(manager.post("/api/projects", json={"title": "订单管理"}), 201)
            path = "/api/projects/" + project["id"]
            self.assertEqual(stranger.get(path).status_code, 404)
            self.assertEqual(tester.get(path).status_code, 404)
            self.ok(manager.post(path + "/members", json={"account": member["account"], "role": "tester"}), 201)
            self.assertEqual(tester.post(path + "/members", json={"account": "stranger@test.local", "role": "tester"}).status_code, 403)
            self.assertEqual(manager.delete(path + "/members/" + owner["id"]).status_code, 409)
            self.assertEqual(self.ok(tester.get(path))["members"], [])
            with patch("starlette.requests.Request.form", side_effect=AssertionError("Unauthorized upload must not be parsed")):
                self.ok(stranger.post(path + "/documents", files={"upload": ("empty.docx", b"")}), 404)

            doc = Document()
            doc.add_paragraph("用户可以创建订单。")
            table = doc.add_table(rows=1, cols=1)
            table.cell(0, 0).text = "订单超时后自动关闭。"
            docx = BytesIO()
            doc.save(docx)
            parsed = self.ok(tester.post(path + "/documents", files={"upload": ("需求.docx", docx.getvalue())}))
            self.assertIn("自动关闭", parsed["text"])
            pdf = BytesIO()
            writer = canvas.Canvas(pdf)
            writer.drawString(40, 750, "Users can open orders.")
            writer.save()
            self.assertIn("open orders", self.ok(tester.post(path + "/documents", files={"upload": ("requirements.pdf", pdf.getvalue())}))["text"])
            self.assertEqual(tester.post(path + "/documents", files={"upload": ("requirements.txt", b"abc")}).status_code, 415)
            self.ok(tester.post(path + "/documents", files={"upload": ("empty.docx", b"")}), 413)
            self.ok(tester.post(path + "/documents", files={"upload": ("unreadable.pdf", b"Incomplete test fixture")}), 422)
            long_doc = Document()
            long_doc.add_paragraph("示" * 30_001)
            long_docx = BytesIO()
            long_doc.save(long_docx)
            self.ok(tester.post(path + "/documents", files={"upload": ("long.docx", long_docx.getvalue())}), 413)
            self.ok(tester.post(path + "/analyze", json={"text": " "}), 422)

            analysis = self.ok(tester.post(path + "/analyze", json={"text": parsed["text"]}))
            self.assertEqual(len(analysis["points"]), 2)
            suite = self.ok(tester.post(path + "/suites", json={
                **parsed, "title": "订单关闭", "points": analysis["points"], "types": ["功能"],
            }), 201)
            endpoint = "/api/suites/" + suite["id"]
            self.assertEqual(stranger.get(endpoint).status_code, 404)
            original = suite["cases"]
            for test in original:
                revision = suite["revision"]
                update = {**test, "expected": "", "revision": revision}
                case_url = endpoint + "/cases/" + test["id"]
                suite = self.ok(tester.put(case_url, json=update))
                self.assertEqual(tester.put(case_url, json=update).status_code, 409)
            suite = self.ok(tester.post(endpoint + "/evaluate", json={"revision": suite["revision"]}))
            self.assertEqual(suite["report"]["covered"], 0)
            self.assertEqual(suite["report"]["weights"], [30, 25, 20, 15, 10])
            self.assertEqual(suite["versions"][0]["cases"], original)
            suite = self.ok(tester.post(endpoint + "/versions/1/evaluate"))
            self.assertEqual(suite["versions"][0]["report"]["covered"], 2)
            with SessionLocal() as db:
                saved = db.scalar(select(Version).where(Version.suite_id == suite["id"], Version.number == 1))
                saved.report = {**saved.report, "ruleset": "qwenqa-v1"}
                db.commit()
            suite = self.ok(tester.post(endpoint + "/versions/1/evaluate"))
            self.assertEqual(suite["versions"][0]["report"]["ruleset"], quality.RULESET)
            self.assertEqual(suite["versions"][0]["cases"], original)
            plan = self.ok(tester.post(endpoint + "/plans", json={"revision": suite["revision"]}), 201)
            additions = [item for item in plan["suggestions"] if item["kind"] == "add"]
            self.assertEqual(len(additions), 2)
            apply = endpoint + "/plans/" + plan["id"] + "/apply"
            selected = {"accepted": [additions[0]["id"]]}
            with patch("app.quality.assess", side_effect=HTTPException(502, "测试复评失败")):
                self.assertEqual(tester.post(apply, json=selected).status_code, 502)
            self.assertEqual(self.ok(tester.get(endpoint))["revision"], suite["revision"])
            result = self.ok(tester.post(apply, json=selected))
            self.assertEqual(len(result["versions"]), 2)
            self.assertEqual(result["report"]["covered"], 1)
            self.assertEqual(result["versions"][1]["baseReport"]["covered"], 0)
            self.assertEqual(len(result["cases"]), len(original) + 1)
            self.assertEqual(result["versions"][0]["cases"], original)
            self.assertEqual(self.ok(tester.post(apply, json=selected))["revision"], result["revision"])
            listed = self.ok(tester.get("/api/projects"))
            self.assertEqual(listed, [self.ok(tester.get(path))["project"]])
            drilldown = path + "/cases?type=功能"
            self.ok(stranger.get(drilldown), 404)
            groups = self.ok(tester.get(drilldown))
            self.assertEqual(groups, [{
                "suiteId": suite["id"], "suiteTitle": suite["title"], "version": "V2.0",
                "cases": [case for case in result["versions"][1]["cases"] if case["type"] == "功能"],
            }])
            self.assertEqual(self.ok(tester.get(path + "/cases?type=安全")), [])
            self.ok(stranger.patch(endpoint, json={"title": "其他账号修改"}), 404)
            self.ok(tester.patch(endpoint, json={"title": "   "}), 422)
            self.ok(tester.patch(endpoint, json={"title": "用" * 25}), 422)
            new_title = "用" * 24
            renamed = self.ok(tester.patch(endpoint, json={"title": "  " + new_title + "  "}))
            self.assertEqual(renamed["title"], new_title)
            persisted = self.ok(tester.get(endpoint))
            self.assertEqual(persisted["revision"], result["revision"])
            self.assertEqual(persisted["versions"], result["versions"])
            self.assertEqual(persisted["report"], result["report"])

            xlsx = tester.get(endpoint + "/export/xlsx?version=2")
            self.assertEqual(xlsx.status_code, 200)
            self.assertIn(".xlsx", xlsx.headers["content-disposition"])
            workbook = load_workbook(BytesIO(xlsx.content), read_only=True)
            self.assertEqual(len(list(workbook["测试用例"].values)), 4)
            report = tester.get(endpoint + "/export/pdf?version=2")
            self.assertEqual(report.status_code, 200)
            self.assertGreater(len(PdfReader(BytesIO(report.content)).pages), 0)
            self.assertEqual(manager.delete(path + "/members/" + member["id"]).status_code, 204)
            self.assertEqual(tester.get(endpoint + "/export/xlsx").status_code, 404)
            self.assertEqual(manager.post("/api/auth/logout").status_code, 204)
            self.assertEqual(manager.get("/api/projects").status_code, 401)

    def test_cloud_assessment_uses_semantics(self):
        points = [{"id": "REQ-01", "text": "账号连续错误五次后锁定。"}]
        case = {**quality.template_case(points[0]), "id": "TC-001", "steps": "输错密码一次。", "expected": "显示密码错误。"}
        provider = quality.Judgments(judgments=[quality.Judgment(
            case_id="TC-001", point_id="REQ-01", verdict="partial", reason="未验证第五次失败触发账号锁定。",
        )])
        checklist = quality.Checklist(points=[quality.PointChecks(point_id="REQ-01", conditions=["第五次失败后锁定"])])
        with patch.dict(os.environ, {"QWEN_MODE": "cloud"}), patch("app.quality.model_call", side_effect=[checklist, provider]):
            result = quality.assess([case], points)
        self.assertEqual(result["scores"][0], 0)
        self.assertEqual(result["scores"][2], 100)
        self.assertIn("第五次", result["coverage"][0]["evidence"][0]["reason"])

    def test_evaluation_stream_reports_progress_and_saves_only_on_completion(self):
        with TestClient(app, client=("127.0.0.3", 50000)) as client:
            self.authenticate(client, "stream-assessment@test.local")
            project = self.ok(client.post("/api/projects", json={"title": "会议室预约"}), 201)
            suites_path = "/api/projects/" + project["id"] + "/suites"
            source = {
                "text": "用户可预约空闲会议室。", "title": "约" * 24,
                "points": [{"id": "REQ-01", "text": "用户可预约空闲会议室。"}], "types": ["功能"],
            }
            self.ok(client.post(suites_path + "/stream", json={**source, "title": "约" * 25}), 422)
            suite = self.ok(client.post(suites_path, json=source), 201)
            path = "/api/suites/" + suite["id"]
            accept = {"Accept": "application/x-ndjson"}
            payload = {"revision": suite["revision"]}

            def interrupted(*_):
                yield {"stage": "requirements", "done": 0, "total": 1}
                raise HTTPException(504, "等待百炼响应超时，请稍后重试。")

            with patch("app.quality.assessment_events", interrupted):
                response = client.post(path + "/evaluate", headers=accept, json=payload)
            events = [json.loads(line) for line in response.iter_lines()]
            self.assertEqual([event["type"] for event in events], ["progress", "error"])
            self.assertIn("超时", events[-1]["detail"])
            self.assertEqual(self.ok(client.get(path))["revision"], suite["revision"])
            self.assertIsNone(self.ok(client.get(path))["report"])

            response = client.post(path + "/evaluate", headers=accept, json=payload)
            events = [json.loads(line) for line in response.iter_lines()]
            self.assertEqual(events[0], {"type": "progress", "stage": "scoring"})
            self.assertEqual(events[1]["type"], "complete")
            self.assertEqual(len(events[1]["suite"]["report"]["scores"]), 5)
            self.assertEqual(self.ok(client.get(path))["report"], events[1]["suite"]["report"])
            version = client.post(path + "/versions/1/evaluate", headers=accept)
            self.assertEqual(json.loads(version.text)["type"], "complete")

    def test_assessment_batches_can_review_two_groups_concurrently(self):
        both_started = Barrier(2, timeout=2)

        def review(items):
            both_started.wait()
            return items

        self.assertEqual(list(quality.assessment_batches([1, 2, 3], 2, review)), [(2, [1, 2]), (3, [3])])

    def test_quality_flags_wrong_arithmetic_unverified_boundaries_and_repetition(self):
        points = [
            {"id": "REQ-01", "text": "折扣码在 2026-12-05 00:00（含）至 2026-12-12 00:00（不含）有效。"},
            {"id": "REQ-02", "text": "应用折扣后显示应付金额。"},
        ]
        first = {**quality.template_case(points[0]), "id": "TC-001", "setup": "系统时间为 2026-12-05 00:00:01",
                 "expected": "折扣成功。"}
        second = {**quality.template_case(points[1]), "id": "TC-002", "expected": "最终应付 = 100 + 10 + 10 - 20 = 90 元"}
        third = {**first, "id": "TC-003", "point": "REQ-02"}
        checklist = quality.Checklist(points=[
            quality.PointChecks(point_id=point["id"], conditions=[point["text"]]) for point in points
        ])
        judgments = quality.Judgments(judgments=[
            quality.Judgment(
                case_id=case["id"], point_id=case["point"], verdict="covered", reason="模型认为已验证",
                proofs=[quality.ConditionProof(condition=1, input_quote=case["setup"], expected_quote=case["expected"])],
            ) for case in (first, second, third)
        ], repetitions=[quality.Repetition(case_id="TC-003", other_id="TC-001", reason="相同时间和同一折扣动作")])
        with patch.dict(os.environ, {"QWEN_MODE": "cloud"}), patch("app.quality.model_call", side_effect=[checklist, judgments]):
            report = quality.assess([first, second, third], points)
        self.assertFalse(report["coverage"][0]["covered"])
        self.assertTrue(any("2026-12-05 00:00" in value for value in report["coverage"][0]["missingConditions"]))
        self.assertEqual(report["scores"][1], 66.7)
        self.assertEqual(report["scores"][4], 66.7)
        self.assertTrue(any(issue["id"] == "TC-002" and "100" in issue["detail"] for issue in report["issues"]))
        self.assertEqual(quality.arithmetic_issue("应付 = 150 + 10 + 15 - 20 = 155 元"), "")
        self.assertEqual(quality.missing_time_boundaries(points[0]["text"], [
            {"steps": "将系统时间设为 2026-12-05 00:00:00"},
        ]), ["2026-12-12 00:00"])

    def test_cloud_requirements_keep_source_evidence(self):
        source = "登录成功后跳转首页。登录失败时提示原因。"
        response = quality.Analysis(types=["功能"], points=[
            quality.ExtractedPoint(text="跳转首页", evidence="登录成功后跳转首页。"),
            quality.ExtractedPoint(text="重复表达", evidence="登录成功后跳转首页。"),
            quality.ExtractedPoint(text="提示失败原因", evidence="登录失败时提示原因。"),
            quality.ExtractedPoint(text="重复失败时禁用账户", evidence="账户锁定十分钟。"),
        ])
        with patch.dict(os.environ, {"QWEN_MODE": "cloud"}), patch("app.quality.model_call", return_value=response):
            result = quality.analyze(source)
        self.assertEqual([point["text"] for point in result["points"]], ["跳转首页", "提示失败原因"])

    def test_stream_decoder_emits_complete_cases_before_the_rest_arrives(self):
        point = {"id": "REQ-01", "text": '显示含有引号和右括号的文字 "}"。'}
        first = quality.template_case(point)
        second = {**first, "title": "边界", "type": "边界"}
        encoded = json.dumps(first, ensure_ascii=False)
        arrived = []

        def chunks():
            yield '{"ca'
            yield 'ses":[' + encoded[:30]
            yield encoded[30:]
            arrived.append("last")
            yield "," + json.dumps(second, ensure_ascii=False) + "]}"

        stream = quality.decode_case_stream(chunks())
        self.assertEqual(next(stream).model_dump(), first)
        self.assertEqual(arrived, [])
        self.assertEqual([item.model_dump() for item in stream], [second])

        incomplete = quality.decode_case_stream(['{"cases":[' + encoded])
        self.assertEqual(next(incomplete).model_dump(), first)
        with self.assertRaises(ValidationError):
            next(incomplete)

    def test_stream_persists_only_after_completion(self):
        with TestClient(app) as api:
            self.authenticate(api, "stream@test.local")
            project = self.ok(api.post("/api/projects", json={"title": "流式生成"}), 201)
            project_url = "/api/projects/" + project["id"]
            point = {"id": "REQ-01", "text": "允许客户取消未支付订单。"}
            payload = {"title": "订单取消", "text": point["text"], "points": [point], "types": ["功能", "边界"]}

            def read_stream():
                with api.stream("POST", project_url + "/suites/stream", json=payload) as response:
                    self.assertEqual(response.status_code, 200)
                    self.assertIn("application/x-ndjson", response.headers["content-type"])
                    return [json.loads(line) for line in response.iter_lines() if line]

            def failed_stream(*args, **kwargs):
                yield quality.template_case(point)
                raise HTTPException(502, "生成流中断")

            with patch("app.quality.generate_cases", side_effect=failed_stream):
                events = read_stream()
            self.assertEqual([event["type"] for event in events], ["start", "case", "error"])
            self.assertEqual(self.ok(api.get(project_url))["suites"], [])

            events = read_stream()
            self.assertEqual([event["type"] for event in events], ["start", "case", "case", "complete"])
            suite = events[-1]["suite"]
            self.assertEqual(suite["versions"][0]["cases"], [event["case"] for event in events[1:3]])
            self.assertEqual(self.ok(api.get(project_url))["suites"][0]["version"], "V1.0")


if __name__ == "__main__":
    unittest.main()
