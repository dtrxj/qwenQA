"""Run with python -m tests.benchmark_projects. Uses synthetic SQLite data."""

import json
import os
import statistics
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import event


def main():
    with tempfile.TemporaryDirectory() as directory:
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(directory) / "benchmark.sqlite3").as_posix()
        os.environ["QWEN_MODE"] = "local"

        from app.db import Member, Project, SessionLocal, Suite, Version, engine
        from app.main import app

        cases = [{"id": f"TC-{index:03}", "title": f"示例下载流程 {index}", "type": "功能",
                  "point": "REQ-01", "setup": "账户已登录", "data": "使用测试文件",
                  "steps": "选择文件并下载", "expected": "文件下载成功"} for index in range(1, 21)]
        query_count = 0

        def count_query(*_):
            nonlocal query_count
            query_count += 1

        try:
            with TestClient(app) as client:
                credentials = {"account": "benchmark@example.test", "password": "Synthetic-password-123"}
                account = client.post("/api/auth/register", json={**credentials, "name": "基准用户"})
                account.raise_for_status()
                client.post("/api/auth/login", json=credentials).raise_for_status()
                with SessionLocal.begin() as db:
                    for index in range(20):
                        project = Project(title=f"示例项目 {index}", description="性能测试数据")
                        db.add(project)
                        db.flush()
                        db.add(Member(project_id=project.id, user_id=account.json()["id"], role="manager"))
                        for number in range(3):
                            suite = Suite(project_id=project.id, title=f"用例集 {number}", source="测试需求",
                                          text="允许下载测试文件。", points=[{"id": "REQ-01", "text": "下载测试文件"}],
                                          types=["功能"], cases=cases, case_sequence=len(cases))
                            db.add(suite)
                            db.flush()
                            db.add_all(Version(suite_id=suite.id, number=version, source="基准数据",
                                               cases=cases, report={"score": 85.0}) for version in (1, 2))
                client.get("/api/projects").raise_for_status()
                event.listen(engine, "before_cursor_execute", count_query)
                elapsed = []
                for _ in range(40):
                    start = time.perf_counter()
                    response = client.get("/api/projects")
                    elapsed.append((time.perf_counter() - start) * 1000)
                    response.raise_for_status()
                    projects = response.json()
                    assert len(projects) == 20 and all(row["cases"] == 60 and row["score"] == 85 for row in projects)
                print(json.dumps({
                    "projects": 20, "suites": 60, "historical_versions": 120, "requests": len(elapsed),
                    "sql_per_request": query_count // len(elapsed),
                    "p50_ms": round(statistics.median(elapsed), 1),
                    "p95_ms": round(sorted(elapsed)[37], 1),
                }))
                event.remove(engine, "before_cursor_execute", count_query)
                start = time.perf_counter()
                with ThreadPoolExecutor(max_workers=8) as pool:
                    responses = list(pool.map(lambda _: client.get("/api/projects"), range(40)))
                duration = time.perf_counter() - start
                for response in responses:
                    response.raise_for_status()
                    assert len(response.json()) == 20
                print(json.dumps({"workers": 8, "requests": len(responses),
                                  "requests_per_second": round(len(responses) / duration, 1)}))
        finally:
            if event.contains(engine, "before_cursor_execute", count_query):
                event.remove(engine, "before_cursor_execute", count_query)
            engine.dispose()


if __name__ == "__main__":
    main()
