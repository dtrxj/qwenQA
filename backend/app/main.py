import hashlib
import hmac
import json
import os
import secrets
from collections import defaultdict
from contextlib import asynccontextmanager, closing
from datetime import timedelta
from pathlib import Path
from threading import BoundedSemaphore
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Cookie, Depends, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError, TimeoutError
from sqlalchemy.orm import Session, defer
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import files, quality
from .db import Base, CloudUsage, Login, Member, Plan, Project, SessionLocal, Suite, User, Version, engine, now, session, stamp
from .protection import RequestProtection, public_origin
from .schemas import AnalyzeIn, ApplyIn, CaseType, Credentials, EditIn, GenerateIn, MAX_CASES, MemberIn, ProjectIn, Registration, RenameSuiteIn, RevisionIn, RoleIn

PUBLIC_ORIGIN = public_origin()
COOKIE = "__Host-qwenqa_session" if PUBLIC_ORIGIN else "qwenqa_session"
SESSION_HOURS = 12
PBKDF_ROUNDS = 600_000
document_slots = BoundedSemaphore(2)
ROLES = {"manager": "项目管理者", "tester": "测试人员"}
Db = Annotated[Session, Depends(session)]


@asynccontextmanager
async def lifespan(_):
    if PUBLIC_ORIGIN:
        invite = os.getenv("REGISTRATION_INVITE_CODE", "")
        if invite and not 24 <= len(invite) <= 256:
            raise RuntimeError("REGISTRATION_INVITE_CODE 需要 24 至 256 个字符。")
        if quality.mode() == "cloud":
            quality.model_url()
            quality.daily_model_limit()
            if not os.getenv("DASHSCOPE_API_KEY"):
                raise RuntimeError("生产百炼模式需要配置 DASHSCOPE_API_KEY。")
    if engine.dialect.name == "sqlite" or os.getenv("AUTO_CREATE_SCHEMA") == "1":
        Base.metadata.create_all(engine)
    yield


app = FastAPI(title="QwenQA API", version="1.0", lifespan=lifespan,
              openapi_url=None if PUBLIC_ORIGIN else "/openapi.json")
if PUBLIC_ORIGIN:
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=[urlsplit(PUBLIC_ORIGIN).hostname])
app.add_middleware(RequestProtection, origin=PUBLIC_ORIGIN)
api = APIRouter(prefix="/api")


@app.exception_handler(RequestValidationError)
async def invalid_request(_, error: RequestValidationError):
    errors = [{key: item[key] for key in ("type", "loc", "msg")} for item in error.errors()]
    return JSONResponse({"detail": errors}, status_code=422)


@app.exception_handler(TimeoutError)
@app.exception_handler(OperationalError)
async def database_unavailable(_, __):
    return JSONResponse({"detail": "数据库暂时不可用，请稍后重试。"}, status_code=503)


def password_hash(password: str, salt: str) -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), PBKDF_ROUNDS)
    return salt + ":" + digest.hex()


def digest_token(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def identity(db: Db, token: Annotated[str | None, Cookie(alias=COOKIE)] = None) -> User:
    login = db.get(Login, digest_token(token)) if token else None
    if not login or login.expires <= now():
        raise HTTPException(401, "登录已失效，请重新登录。")
    return db.get(User, login.user_id)


Identity = Annotated[User, Depends(identity)]


@api.get("/health")
def health():
    registration = "invite" if os.getenv("REGISTRATION_INVITE_CODE") else ("closed" if PUBLIC_ORIGIN else "open")
    return {"status": "ok", "mode": quality.mode(), "ruleset": quality.RULESET,
            "registration": registration, "registrationMinPasswordLength": 15 if PUBLIC_ORIGIN else 8}


@api.get("/ready")
def ready(db: Db):
    try:
        db.execute(select(User.id).limit(1))
        if PUBLIC_ORIGIN and quality.mode() == "cloud":
            db.execute(select(CloudUsage.day).limit(1))
    except SQLAlchemyError as error:
        raise HTTPException(503, "数据库当前不可用。") from error
    return {"status": "ready"}


@api.post("/auth/register", status_code=201)
def register(payload: Registration, db: Db):
    invite = os.getenv("REGISTRATION_INVITE_CODE", "")
    if PUBLIC_ORIGIN and not invite:
        raise HTTPException(403, "暂未开放账号注册，请联系管理员。")
    if invite and not hmac.compare_digest(payload.inviteCode.encode(), invite.encode()):
        raise HTTPException(403, "邀请码无效，请联系管理员。")
    if PUBLIC_ORIGIN and len(payload.password) < 15:
        raise HTTPException(422, "新账号密码至少需要 15 个字符。")
    user = User(account=payload.account.lower(), name=payload.name, password_hash=password_hash(payload.password, secrets.token_hex(16)))
    db.add(user)
    try:
        db.commit()
    except IntegrityError as error:
        raise HTTPException(409, "该账号已注册。") from error
    return user_info(user)


@api.post("/auth/login")
def login(payload: Credentials, request_response: Response, db: Db):
    user = db.scalar(select(User).where(User.account == payload.account.lower()))
    salt = user.password_hash.partition(":")[0] if user else "00" * 16
    candidate = password_hash(payload.password, salt)
    if not user or not hmac.compare_digest(candidate, user.password_hash):
        raise HTTPException(401, "账号或密码不正确。")
    token = secrets.token_urlsafe(32)
    db.execute(delete(Login).where(Login.expires <= now()))
    db.add(Login(digest=digest_token(token), user_id=user.id, expires=now() + timedelta(hours=SESSION_HOURS)))
    db.commit()
    request_response.set_cookie(
        COOKIE, token, max_age=SESSION_HOURS * 3600, httponly=True, samesite="lax",
        secure=bool(PUBLIC_ORIGIN) or os.getenv("COOKIE_SECURE") == "1",
    )
    return user_info(user)


@api.post("/auth/logout", status_code=204)
def logout(db: Db, token: Annotated[str | None, Cookie(alias=COOKIE)] = None):
    if token:
        db.execute(delete(Login).where(Login.digest == digest_token(token)))
        db.commit()
    response = Response(status_code=204)
    response.delete_cookie(COOKIE, secure=bool(PUBLIC_ORIGIN) or os.getenv("COOKIE_SECURE") == "1", httponly=True, samesite="lax")
    return response


@api.get("/auth/me")
def me(user: Identity):
    return user_info(user)


def user_info(user: User) -> dict:
    return {"id": user.id, "account": user.account, "name": user.name}


def require_member(db: Session, project_id: str, user: User, manager: bool = False) -> Member:
    member = db.get(Member, (project_id, user.id))
    if not member:
        raise HTTPException(404, "项目不存在或当前账号无权访问。")
    if manager and member.role != "manager":
        raise HTTPException(403, "该操作需要项目管理权限。")
    return member


def project_info(project: Project, member: Member, suites: list[dict], members: int) -> dict:
    scored = [suite["officialScore"] for suite in suites if suite["officialScore"] is not None]
    return {"id": project.id, "title": project.title, "description": project.description, "role": ROLES[member.role],
            "roleKey": member.role, "updated": stamp(project.updated), "suites": len(suites), "members": members,
            "cases": sum(suite["officialCaseCount"] for suite in suites),
            "score": round(sum(scored) / len(scored), 1) if scored else None}


def latest_versions(db: Session, suite_ids: list[str]) -> dict:
    if not suite_ids:
        return {}
    latest = select(Version.suite_id, func.max(Version.number).label("number")).where(
        Version.suite_id.in_(suite_ids)
    ).group_by(Version.suite_id).subquery()
    return {version.suite_id: version for version in db.scalars(
        select(Version).join(latest, (Version.suite_id == latest.c.suite_id) & (Version.number == latest.c.number))
    )}


def suite_info(suite: Suite, latest: Version | None = None) -> dict:
    return {"id": suite.id, "projectId": suite.project_id, "title": suite.title, "source": suite.source,
            "pointsCount": len(suite.points), "caseCount": len(suite.cases), "revision": suite.revision,
            "officialCaseCount": len(latest.cases) if latest else 0,
            "version": f"V{latest.number}.0" if latest else None,
            "score": suite.work_report["score"] if suite.work_report else None,
            "officialScore": latest.report["score"] if latest and latest.report else None,
            "updated": stamp(suite.updated)}


def summaries(db, project_id):
    suites = list(db.scalars(select(Suite).options(defer(Suite.text), defer(Suite.types))
                            .where(Suite.project_id == project_id).order_by(Suite.updated.desc())))
    latest = latest_versions(db, [suite.id for suite in suites])
    return [suite_info(suite, latest.get(suite.id)) for suite in suites], latest


@api.get("/projects")
def projects(db: Db, user: Identity):
    rows = db.execute(select(Project, Member).join(Member, Project.id == Member.project_id)
                      .where(Member.user_id == user.id).order_by(Project.updated.desc())).all()
    project_ids = [project.id for project, _ in rows]
    if not project_ids:
        return []
    latest = select(Version.suite_id, func.max(Version.number).label("number")).join(Suite).where(
        Suite.project_id.in_(project_ids)
    ).group_by(Version.suite_id).subquery()
    array_length = func.json_array_length if db.bind.dialect.name == "sqlite" else func.json_length
    summaries_by_project = defaultdict(list)
    for project_id, count, score in db.execute(
        select(Suite.project_id, func.coalesce(array_length(Version.cases), 0), Version.report["score"].as_float())
        .outerjoin(latest, Suite.id == latest.c.suite_id)
        .outerjoin(Version, (Version.suite_id == latest.c.suite_id) & (Version.number == latest.c.number))
        .where(Suite.project_id.in_(project_ids))
    ):
        summaries_by_project[project_id].append({"officialCaseCount": count, "officialScore": score})
    member_counts = dict(db.execute(
        select(Member.project_id, func.count()).where(Member.project_id.in_(project_ids)).group_by(Member.project_id)
    ).all())
    return [project_info(project, membership, summaries_by_project[project.id], member_counts.get(project.id, 0))
            for project, membership in rows]


@api.post("/projects", status_code=201)
def create_project(payload: ProjectIn, db: Db, user: Identity):
    project = Project(**payload.model_dump())
    db.add(project)
    db.flush()
    member = Member(project_id=project.id, user_id=user.id, role="manager")
    db.add(member)
    db.commit()
    return project_info(project, member, [], 1)


def members_data(db, project_id):
    rows = db.execute(select(Member, User).join(User, Member.user_id == User.id)
                      .where(Member.project_id == project_id).order_by(Member.joined)).all()
    return [{**user_info(user), "role": ROLES[member.role], "roleKey": member.role, "joined": stamp(member.joined)}
            for member, user in rows]


@api.get("/projects/{project_id}")
def get_project(project_id: str, db: Db, user: Identity):
    membership = require_member(db, project_id, user)
    project = db.get(Project, project_id)
    suites, latest = summaries(db, project_id)
    members = members_data(db, project_id)
    distribution: dict[str, int] = {}
    for version in latest.values():
        for case in version.cases:
            kind = case["type"]
            distribution[kind] = distribution.get(kind, 0) + 1
    return {"project": project_info(project, membership, suites, len(members)), "suites": suites,
            "members": members if membership.role == "manager" else [], "distribution": distribution}


@api.get("/projects/{project_id}/cases")
def project_cases(project_id: str, kind: Annotated[CaseType, Query(alias="type")], db: Db, user: Identity):
    require_member(db, project_id, user)
    suites = db.execute(select(Suite.id, Suite.title).where(Suite.project_id == project_id)
                        .order_by(Suite.updated.desc())).all()
    latest = latest_versions(db, [suite_id for suite_id, _ in suites])
    groups = []
    for suite_id, title in suites:
        version = latest.get(suite_id)
        matches = [case for case in version.cases if case["type"] == kind] if version else []
        if matches:
            groups.append({"suiteId": suite_id, "suiteTitle": title, "version": f"V{version.number}.0", "cases": matches})
    return groups


def lock_members(db: Session, project_id: str, user: User):
    # An update acquires a write lock in both SQLite and MySQL before checking the last manager.
    db.execute(update(Project).where(Project.id == project_id).values(updated=now()))
    require_member(db, project_id, user, manager=True)


@api.post("/projects/{project_id}/members", status_code=201)
def add_member(project_id: str, payload: MemberIn, db: Db, user: Identity):
    lock_members(db, project_id, user)
    target = db.scalar(select(User).where(User.account == payload.account.lower()))
    if not target:
        raise HTTPException(404, "找不到该账号，请先完成注册。")
    if db.get(Member, (project_id, target.id)):
        raise HTTPException(409, "该账号已在项目中。")
    db.add(Member(project_id=project_id, user_id=target.id, role=payload.role))
    db.commit()
    return members_data(db, project_id)


def editable_member(db: Session, project_id: str, target: str, user: User, next_role: str | None) -> Member:
    lock_members(db, project_id, user)
    member = db.get(Member, (project_id, target))
    if not member:
        raise HTTPException(404, "项目成员不存在。")
    if member.role == "manager" and next_role != "manager":
        managers = db.scalar(select(func.count()).select_from(Member).where(Member.project_id == project_id, Member.role == "manager"))
        if managers <= 1:
            raise HTTPException(409, "项目至少需要保留一名管理者。")
    return member


@api.patch("/projects/{project_id}/members/{target}")
def change_member(project_id: str, target: str, payload: RoleIn, db: Db, user: Identity):
    member = editable_member(db, project_id, target, user, payload.role)
    member.role = payload.role
    db.commit()
    return {"status": "updated"}


@api.delete("/projects/{project_id}/members/{target}", status_code=204)
def remove_member(project_id: str, target: str, db: Db, user: Identity):
    db.delete(editable_member(db, project_id, target, user, None))
    db.commit()


@api.post("/projects/{project_id}/documents")
async def parse_document(project_id: str, request: Request, db: Db, user: Identity):
    await run_in_threadpool(require_member, db, project_id, user)
    await run_in_threadpool(db.close)
    if not request.headers.get("content-type", "").lower().startswith("multipart/form-data"):
        raise HTTPException(415, "请使用表单上传 Word 或 PDF 文件。")
    if not document_slots.acquire(blocking=False):
        raise HTTPException(503, "文档处理繁忙，请稍后重试。", headers={"Retry-After": "3"})
    try:
        async with request.form(max_files=1, max_fields=0) as form:
            upload = form.get("upload")
            if not isinstance(upload, UploadFile):
                raise HTTPException(422, "请选择需要上传的文件。")
            return await run_in_threadpool(files.parse_document, upload)
    finally:
        document_slots.release()


@api.post("/projects/{project_id}/analyze")
def analyze(project_id: str, payload: AnalyzeIn, db: Db, user: Identity):
    require_member(db, project_id, user)
    db.commit()
    return quality.analyze(payload.text)


@api.post("/projects/{project_id}/suites", status_code=201)
def generate(project_id: str, payload: GenerateIn, db: Db, user: Identity):
    require_member(db, project_id, user)
    db.commit()
    points = [point.model_dump() for point in payload.points]
    cases = quality.generate(payload.text, points, payload.types)
    cases = [{**case, "id": f"TC-{index:03}"} for index, case in enumerate(cases, 1)]
    return save_generated_suite(db, user, project_id, payload, points, cases)


def save_generated_suite(db: Session, user: User, project_id: str, payload: GenerateIn, points: list[dict], cases: list[dict]):
    require_member(db, project_id, user)
    suite = Suite(project_id=project_id, title=payload.title, source=payload.source, text=payload.text,
                  points=points, types=payload.types, cases=cases, case_sequence=len(cases))
    db.add(suite)
    db.flush()
    db.add(Version(suite_id=suite.id, number=1, source="首次生成", cases=cases))
    db.get(Project, project_id).updated = now()
    db.commit()
    return suite_detail(db, suite)


def generation_line(event: str, **data) -> str:
    return json.dumps({"type": event, **data}, ensure_ascii=False) + "\n"


@api.post("/projects/{project_id}/suites/stream")
def generate_stream(project_id: str, payload: GenerateIn, db: Db, user: Identity):
    require_member(db, project_id, user)
    db.commit()
    points = [point.model_dump() for point in payload.points]

    def events():
        yield generation_line("start")
        cases = []
        try:
            for index, item in enumerate(quality.generate_cases(payload.text, points, payload.types, streaming=True), 1):
                case = {**item, "id": f"TC-{index:03}"}
                cases.append(case)
                yield generation_line("case", case=case)
            with SessionLocal() as session:
                suite = save_generated_suite(session, user, project_id, payload, points, cases)
        except HTTPException as error:
            yield generation_line("error", detail=error.detail)
            return
        except (TimeoutError, OperationalError):
            yield generation_line("error", detail="数据库暂时不可用，请稍后重试。")
            return
        yield generation_line("complete", suite=suite)

    return StreamingResponse(events(), media_type="application/x-ndjson", headers={
        "Cache-Control": "no-store",
        "X-Accel-Buffering": "no",
    })


def get_suite(db: Session, suite_id: str, user: User) -> Suite:
    suite = db.scalar(select(Suite).join(Member, Member.project_id == Suite.project_id)
                      .where(Suite.id == suite_id, Member.user_id == user.id))
    if not suite:
        raise HTTPException(404, "用例集不存在或当前账号无权访问。")
    return suite


def versions_of(db, suite_id):
    return list(db.scalars(select(Version).where(Version.suite_id == suite_id).order_by(Version.number)))


def version_info(version, points_count):
    return {
        "id": f"V{version.number}.0", "number": version.number, "source": version.source,
        "time": stamp(version.created), "caseCount": len(version.cases), "pointsCount": points_count,
        "covered": version.report["covered"] if version.report else None,
        "scores": version.report["scores"] if version.report else None,
        "report": version.report, "baseReport": version.base_report, "cases": version.cases,
    }


def suite_detail(db: Session, suite: Suite):
    versions = versions_of(db, suite.id)
    return {**suite_info(suite, versions[-1] if versions else None), "rawText": suite.text,
            "points": suite.points, "types": suite.types, "cases": suite.cases, "report": suite.work_report,
            "versions": [version_info(version, len(suite.points)) for version in versions]}


@api.get("/suites/{suite_id}")
def suite(suite_id: str, db: Db, user: Identity):
    return suite_detail(db, get_suite(db, suite_id, user))


@api.patch("/suites/{suite_id}")
def rename_suite(suite_id: str, payload: RenameSuiteIn, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    if suite.title != payload.title:
        suite.title = payload.title
        suite.updated = now()
        db.get(Project, suite.project_id).updated = suite.updated
        db.commit()
    return suite_info(suite, latest_versions(db, [suite_id]).get(suite_id))


def assert_revision(suite: Suite, revision: int):
    if suite.revision != revision:
        raise HTTPException(409, "用例集已被更新，请重新载入后再操作。")


def write_suite(db: Session, suite: Suite, revision: int, **changes):
    result = db.execute(update(Suite).where(Suite.id == suite.id, Suite.revision == revision).values(
        **changes, revision=revision + 1, updated=now()
    ))
    if result.rowcount != 1:
        raise HTTPException(409, "用例集已被更新，请重新载入后再操作。")
    db.get(Project, suite.project_id).updated = now()


def edit_case(db, suite, payload, case_id=None):
    assert_revision(suite, payload.revision)
    data = payload.model_dump(exclude={"revision"})
    if data["point"] and data["point"] not in {point["id"] for point in suite.points}:
        raise HTTPException(422, "所选需求点不属于该用例集。")
    sequence = suite.case_sequence
    if case_id:
        if not any(case["id"] == case_id for case in suite.cases):
            raise HTTPException(404, "用例不存在。")
        cases = [{**data, "id": case_id} if case["id"] == case_id else case for case in suite.cases]
    else:
        if len(suite.cases) >= MAX_CASES:
            raise HTTPException(422, f"一个用例集最多支持 {MAX_CASES} 条用例。")
        sequence += 1
        cases = [*suite.cases, {**data, "id": f"TC-{sequence:03}"}]
    write_suite(db, suite, payload.revision, cases=cases, case_sequence=sequence, work_report=None)
    db.commit()
    return suite_detail(db, suite)


@api.post("/suites/{suite_id}/cases", status_code=201)
def add_case(suite_id: str, payload: EditIn, db: Db, user: Identity):
    return edit_case(db, get_suite(db, suite_id, user), payload)


@api.put("/suites/{suite_id}/cases/{case_id}")
def change_case(suite_id: str, case_id: str, payload: EditIn, db: Db, user: Identity):
    return edit_case(db, get_suite(db, suite_id, user), payload, case_id)


@api.delete("/suites/{suite_id}/cases/{case_id}")
def delete_case(suite_id: str, case_id: str, revision: int, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    assert_revision(suite, revision)
    cases = [case for case in suite.cases if case["id"] != case_id]
    if len(cases) == len(suite.cases):
        raise HTTPException(404, "用例不存在。")
    write_suite(db, suite, revision, cases=cases, work_report=None)
    db.commit()
    return suite_detail(db, suite)


def assessment_response(request: Request, cases, points, save):
    if "application/x-ndjson" not in request.headers.get("accept", ""):
        return save(quality.assess(cases, points) if cases is not None else None)

    def stream():
        try:
            report = None
            if cases is not None:
                with closing(quality.assessment_events(cases, points)) as events:
                    while True:
                        try:
                            yield generation_line("progress", **next(events))
                        except StopIteration as completed:
                            report = completed.value
                            break
            yield generation_line("complete", suite=save(report))
        except HTTPException as error:
            yield generation_line("error", detail=error.detail)
        except (TimeoutError, OperationalError):
            yield generation_line("error", detail="数据库暂时不可用，请稍后重试。")

    return StreamingResponse(stream(), media_type="application/x-ndjson", headers={
        "Cache-Control": "no-store", "X-Accel-Buffering": "no",
    })


@api.post("/suites/{suite_id}/evaluate")
def evaluate(suite_id: str, payload: RevisionIn, request: Request, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    assert_revision(suite, payload.revision)
    if not suite.cases:
        raise HTTPException(422, "请先生成或新增用例。")
    snapshot, points = suite.cases, suite.points
    db.commit()

    def save(report):
        with SessionLocal() as session:
            suite = get_suite(session, suite_id, user)
            write_suite(session, suite, payload.revision, work_report=report)
            for version in reversed(versions_of(session, suite_id)):
                if version.cases == snapshot and version.report is None:
                    version.report = report
                    break
            session.commit()
            return suite_detail(session, suite)

    return assessment_response(request, snapshot, points, save)


def get_version(db, suite_id, number):
    version = db.scalar(select(Version).where(Version.suite_id == suite_id, Version.number == number))
    if not version:
        raise HTTPException(404, "正式版本不存在。")
    return version


@api.post("/suites/{suite_id}/versions/{number}/evaluate")
def evaluate_version(suite_id: str, number: int, request: Request, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    version = get_version(db, suite.id, number)
    previous = version.report
    previous_ruleset = previous.get("ruleset") if previous else None
    snapshot = version.cases if previous_ruleset != quality.RULESET else None
    points = suite.points
    db.commit()

    def save(report):
        with SessionLocal() as session:
            suite = get_suite(session, suite_id, user)
            if report is not None:
                unchanged = Version.report.is_(None) if previous is None else Version.report["ruleset"].as_string() == previous_ruleset
                session.execute(update(Version).where(Version.id == version.id, unchanged).values(report=report))
                session.commit()
            return suite_detail(session, suite)

    return assessment_response(request, snapshot, points, save)


@api.post("/suites/{suite_id}/plans", status_code=201)
def create_plan(suite_id: str, payload: RevisionIn, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    assert_revision(suite, payload.revision)
    if not suite.work_report or suite.work_report.get("ruleset") != quality.RULESET:
        raise HTTPException(409, "请先按当前评分规则评估工作稿。")
    db.commit()
    suggestions = quality.propose(suite.cases, suite.points, suite.work_report, suite.types)
    require_member(db, suite.project_id, user)
    db.refresh(suite)
    assert_revision(suite, payload.revision)
    plan = Plan(suite_id=suite.id, revision=suite.revision, suggestions=suggestions)
    db.add(plan)
    db.commit()
    return {"id": plan.id, "revision": plan.revision, "suggestions": suggestions}


@api.post("/suites/{suite_id}/plans/{plan_id}/apply")
def apply_plan(suite_id: str, plan_id: str, payload: ApplyIn, db: Db, user: Identity):
    suite = get_suite(db, suite_id, user)
    plan = db.get(Plan, plan_id)
    if not plan or plan.suite_id != suite.id:
        raise HTTPException(404, "优化建议不存在。")
    accepted = sorted(set(payload.accepted))
    if len(accepted) != len(payload.accepted) or not set(accepted) <= {item["id"] for item in plan.suggestions}:
        raise HTTPException(422, "采纳项必须为本轮建议中的不同条目。")
    if plan.applied:
        if plan.accepted == accepted:
            return suite_detail(db, suite)
        raise HTTPException(409, "这轮优化已提交。")
    assert_revision(suite, plan.revision)
    cases = {case["id"]: case for case in suite.cases}
    sequence = suite.case_sequence
    for item in plan.suggestions:
        if item["id"] not in accepted:
            continue
        if item["kind"] == "remove":
            del cases[item["target"]]
        else:
            identity = item["target"]
            if item["kind"] == "add":
                sequence += 1
                identity = f"TC-{sequence:03}"
            cases[identity] = {**item["case"], "id": identity}
    snapshot = list(cases.values())
    if not 0 < len(snapshot) <= MAX_CASES:
        raise HTTPException(422, f"优化后的用例数需在 1 至 {MAX_CASES} 之间。")
    original = suite.work_report
    if original.get("ruleset") != quality.RULESET or original["mode"] != quality.mode() or (
        original["mode"] == "cloud" and original["model"] != os.getenv("QWEN_MODEL", "qwen-plus")
    ):
        raise HTTPException(409, "评分规则、模式或模型已变化，请重新评估工作稿并生成建议。")
    db.commit()
    report = quality.assess(snapshot, suite.points)
    require_member(db, suite.project_id, user)
    write_suite(db, suite, plan.revision, cases=snapshot, case_sequence=sequence, work_report=report)
    number = db.scalar(select(func.max(Version.number)).where(Version.suite_id == suite.id)) + 1
    db.add(Version(suite_id=suite.id, number=number, cases=snapshot, source=f"采纳 {len(accepted)} 条建议后复评",
                   report=report, base_report=original))
    plan.applied, plan.accepted = number, accepted
    db.commit()
    return suite_detail(db, suite)


def export_target(db, suite, version):
    if version is None:
        return ("工作稿", suite.cases, suite.work_report, None)
    saved = get_version(db, suite.id, version)
    return (f"V{version}.0", saved.cases, saved.report, saved.base_report)


@api.get("/suites/{suite_id}/export/xlsx")
def export_xlsx(suite_id: str, db: Db, user: Identity, version: int | None = None):
    suite = get_suite(db, suite_id, user)
    label, cases, _, _ = export_target(db, suite, version)
    return files.excel(suite.title, db.get(Project, suite.project_id).title, label, cases)


@api.get("/suites/{suite_id}/export/pdf")
def export_pdf(suite_id: str, db: Db, user: Identity, version: int | None = None):
    suite = get_suite(db, suite_id, user)
    label, _, report, baseline = export_target(db, suite, version)
    if not report:
        raise HTTPException(409, "完成评估后才能导出报告。")
    if baseline and any(baseline.get(key) != report.get(key) for key in ("ruleset", "mode", "model")):
        baseline = None
    return files.pdf(suite.title, db.get(Project, suite.project_id).title, label, report, baseline)


app.include_router(api)
dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if (dist / "index.html").is_file():
    app.mount("/", StaticFiles(directory=dist, html=True), name="frontend")
