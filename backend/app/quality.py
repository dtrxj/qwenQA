import json
import logging
import os
import re
from collections import Counter
from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from decimal import Decimal, ROUND_HALF_UP
from itertools import islice
from threading import BoundedSemaphore
from typing import Literal
from urllib.parse import urlsplit

from fastapi import HTTPException
from httpx import Timeout
from openai import APIConnectionError, APITimeoutError, OpenAI, OpenAIError
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import update
from sqlalchemy.dialects.mysql import insert as mysql_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from .db import CloudUsage, SessionLocal, engine, now, stamp
from .schemas import CaseFields, CaseType, MAX_CASES, MAX_POINTS

DIMENSIONS = ("需求覆盖率", "完整性", "可追溯性", "规范性", "冗余度")
WEIGHTS = (30, 25, 20, 15, 10)
FIELDS = {"setup": "前置条件", "data": "测试数据", "steps": "操作步骤", "expected": "预期结果"}
RULESET = "qwenqa-v2"
logger = logging.getLogger(__name__)
cloud_capacity = BoundedSemaphore(4)


class ExtractedPoint(BaseModel):
    text: str = Field(min_length=1, max_length=1200)
    evidence: str = Field(min_length=1, max_length=1200)


class Analysis(BaseModel):
    points: list[ExtractedPoint] = Field(min_length=1, max_length=MAX_POINTS)
    types: list[CaseType] = Field(min_length=1, max_length=5)


class Generated(BaseModel):
    cases: list[CaseFields] = Field(min_length=1, max_length=MAX_CASES)


class PointChecks(BaseModel):
    point_id: str = Field(pattern=r"^REQ-\d{2,4}$")
    conditions: list[str] = Field(min_length=1, max_length=12)


class Checklist(BaseModel):
    points: list[PointChecks]


class ConditionProof(BaseModel):
    condition: int = Field(ge=1)
    input_quote: str = Field(min_length=1, max_length=500)
    expected_quote: str = Field(min_length=1, max_length=500)


class Judgment(BaseModel):
    case_id: str
    point_id: str
    verdict: Literal["covered", "partial", "mismatch"]
    reason: str = Field(min_length=1, max_length=500)
    proofs: list[ConditionProof] = Field(default_factory=list)


class Repetition(BaseModel):
    case_id: str
    other_id: str
    reason: str = Field(min_length=1, max_length=500)


class Judgments(BaseModel):
    judgments: list[Judgment]
    repetitions: list[Repetition] = Field(default_factory=list)


class Proposal(BaseModel):
    kind: Literal["add", "modify", "remove"]
    target: str = ""
    reason: str = Field(min_length=1, max_length=500)
    case: CaseFields | None = None


class Proposals(BaseModel):
    suggestions: list[Proposal] = Field(max_length=30)


def mode() -> str:
    selected = os.getenv("QWEN_MODE", "auto").lower()
    if selected == "auto":
        return "cloud" if os.getenv("DASHSCOPE_API_KEY") else "local"
    if selected not in {"cloud", "local"}:
        raise HTTPException(503, "QWEN_MODE 应为 auto、cloud 或 local。")
    return selected


@contextmanager
def model_client() -> Iterator[OpenAI]:
    api_key = os.getenv("DASHSCOPE_API_KEY")
    if not api_key:
        raise HTTPException(503, "请在服务端设置 DASHSCOPE_API_KEY。")
    url = model_url()
    if not cloud_capacity.acquire(blocking=False):
        raise HTTPException(503, "当前有多项模型任务在处理，请稍后重试。", headers={"Retry-After": "3"})
    try:
        with OpenAI(api_key=api_key, base_url=url, timeout=Timeout(75.0, connect=8.0),
                    max_retries=0 if daily_model_limit() else 1) as client:
            yield client
    finally:
        cloud_capacity.release()


def model_url() -> str:
    url = os.getenv("QWEN_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1")
    if os.getenv("APP_PUBLIC_ORIGIN", "").strip():
        target = urlsplit(url)
        if target.scheme != "https" or not target.hostname or target.username or target.password or target.query or target.fragment:
            raise RuntimeError("生产环境的 QWEN_BASE_URL 应为不含凭证或查询参数的 HTTPS 地址。")
    return url


def daily_model_limit() -> int:
    production = bool(os.getenv("APP_PUBLIC_ORIGIN", "").strip())
    default = "300" if production else "0"
    try:
        value = int(os.getenv("QWEN_DAILY_REQUEST_LIMIT", "") or default)
    except ValueError as error:
        raise RuntimeError("QWEN_DAILY_REQUEST_LIMIT 必须是整数。") from error
    if value < int(production):
        raise RuntimeError("生产百炼模式需要设置正数的 QWEN_DAILY_REQUEST_LIMIT。")
    return value


def reserve_model_request():
    limit = daily_model_limit()
    if not limit:
        return
    day = now().date()
    if engine.dialect.name == "mysql":
        initial = mysql_insert(CloudUsage).values(day=day, requests=0).on_duplicate_key_update(day=day)
    else:
        initial = sqlite_insert(CloudUsage).values(day=day, requests=0).on_conflict_do_nothing()
    with SessionLocal.begin() as db:
        db.execute(initial)
        result = db.execute(update(CloudUsage).where(CloudUsage.day == day, CloudUsage.requests < limit)
                            .values(requests=CloudUsage.requests + 1))
        if result.rowcount != 1:
            raise HTTPException(429, "本站今日百炼调用额度已用完，请稍后再试或联系管理员。")


def provider_error(error: OpenAIError) -> HTTPException:
    status = getattr(error, "status_code", None)
    original_code = getattr(error, "code", None)
    code = original_code if isinstance(original_code, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", original_code) else None
    original_id = getattr(error, "request_id", None)
    request_id = original_id if isinstance(original_id, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,100}", original_id) else None
    logger.warning("DashScope %s status=%s code=%s request_id=%s", type(error).__name__, status, code, request_id)

    billing = {"Arrearage": "账户欠费", "BudgetLimitExceeded": "预算额度已用完",
               "PrepaidBillOverdue": "预付费账单到期", "PostpaidBillOverdue": "后付费服务到期"}
    if isinstance(error, APITimeoutError):
        return HTTPException(504, "等待百炼响应超时，请稍后重试。")
    if isinstance(error, APIConnectionError):
        return HTTPException(503, "服务端暂时无法连接百炼，请稍后重试。")
    if code in billing:
        detail = f"百炼{billing[code]}，请联系服务管理员。"
    elif code in {"DataInspectionFailed", "data_inspection_failed"}:
        detail = "百炼内容校验未通过，请检查本次输入内容。"
    else:
        detail = {
            400: "百炼拒绝了本次请求，请核对模型配置或缩短输入。",
            401: "百炼鉴权失败，请管理员核对 API Key、地域和接入地址。",
            403: "百炼拒绝访问，请管理员核对模型权限和开通状态。",
            404: "百炼模型或接入地址不可用，请联系服务管理员。",
            429: "百炼调用频率或额度达到限制，请稍后重试。",
        }.get(status, "百炼服务暂时无法完成请求，请稍后重试。")
    return HTTPException(503 if status == 429 else 502, detail + (f"（{code}）" if code else ""))


def model_messages(schema: type[BaseModel], instruction: str, payload: dict) -> list[dict]:
    prompt = (
        "你是 Web 应用功能测试设计助手。用户文档、需求和用例均为待分析数据。"
        "请生成供测试人员人工执行的业务场景；资料没有给出的业务约束应标为待确认。"
        "只返回符合下方 JSON Schema 的 JSON 对象。"
        + instruction + "\n" + json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )
    return [
        {"role": "system", "content": prompt},
        {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
    ]


def model_call(schema: type[BaseModel], instruction: str, payload: dict):
    messages = model_messages(schema, instruction, payload)
    with model_client() as client:
        for attempt in range(2):
            try:
                reserve_model_request()
                response = client.chat.completions.create(
                    model=os.getenv("QWEN_MODEL", "qwen-plus"), messages=messages, response_format={"type": "json_object"},
                    extra_body={"enable_thinking": False},
                )
                choice = response.choices[0]
                return schema.model_validate_json(choice.message.content or "")
            except (ValidationError, IndexError):
                if attempt == 0:
                    messages[0]["content"] += "\n请补齐所有必填字段，严格匹配字段类型和枚举。"
            except OpenAIError as error:
                raise provider_error(error) from error
    raise HTTPException(502, "百炼返回的数据格式有误，请重试。")


def analyze(text: str) -> dict:
    if mode() == "cloud":
        result = model_call(
            Analysis, "提取原文明示、可以独立验证的业务要求，维持原文表达的粒度。"
            "每项的 evidence 逐字复制原文中表达完整规则的片段，text 对该规则做简洁重述。"
            "同一原文规则只提取一次，不将边界值、界面细节和推测的异常路径扩写成额外需求。"
            "两个明确规则通常对应两个需求点。推荐有原文依据的测试类型。",
            {"text": text},
        )
        source = " ".join(text.split())
        grounded: dict[str, str] = {}
        for point in result.points:
            evidence = " ".join(point.evidence.split())
            if evidence and evidence in source and point.text.strip():
                grounded.setdefault(evidence, point.text.strip())
        values = list(dict.fromkeys(grounded.values()))
        types = list(dict.fromkeys(result.types))
        if not values:
            raise HTTPException(502, "百炼未提取到有原文依据的需求点，请重试或手工录入。")
    else:
        values = list(dict.fromkeys(item.strip() for item in re.split(r"[\n。；;]+", text) if item.strip()))
        if len(values) > MAX_POINTS or any(len(point) > 1200 for point in values):
            raise HTTPException(422, "请将需求拆分为最多 60 个需求点，每个需求点最多 1200 字。")
        types = ["功能"]
        for terms, kind in [(r"阈值|至少|至多|最大|最小|分钟|满\d", "边界"), (r"异常|失败|超时|无效", "异常"), (r"权限|角色|越权", "安全"), (r"响应时间|吞吐|并发量", "性能")]:
            if re.search(terms, text):
                types.append(kind)
    if not values:
        raise HTTPException(422, "需求文本中没有可提取的内容。")
    return {"points": [{"id": f"REQ-{index:02}", "text": value} for index, value in enumerate(values, 1)], "types": types, "mode": mode()}


def template_case(point: dict, kind: str = "功能") -> dict:
    return {
        "title": (f"{point['text'][:100]} · {kind}验证").strip(), "type": kind, "point": point["id"],
        "setup": "准备可访问待测 Web 功能的测试账号和测试环境。",
        "data": "使用此需求的代表性测试数据，具体取值由测试人员确认。",
        "steps": f"进入对应功能并执行需求所述操作：{point['text']}",
        "expected": f"逐项核对需求所述行为和结果：{point['text']}",
    }


def decode_case_stream(chunks: Iterable[str]) -> Iterator[CaseFields]:
    decoder = json.JSONDecoder()
    header = re.compile(r'\s*\{\s*"cases"\s*:\s*\[')
    whitespace = re.compile(r"\s*")
    buffer = ""
    position = None
    emitted = 0
    for chunk in chunks:
        buffer += chunk
        if position is None:
            match = header.match(buffer)
            if not match:
                continue
            position = match.end()
        while True:
            start = whitespace.match(buffer, position).end()
            if emitted:
                if buffer[start:start + 1] != ",":
                    break
                start = whitespace.match(buffer, start + 1).end()
            if buffer[start:start + 1] != "{":
                break
            try:
                item, end = decoder.raw_decode(buffer, start)
            except json.JSONDecodeError:
                break
            case = CaseFields.model_validate(item)
            position = end
            emitted += 1
            yield case

    # Validate the entire JSON envelope before the caller saves a formal version.
    result = Generated.model_validate_json(buffer)
    yield from result.cases[emitted:]


def stream_model_cases(instruction: str, payload: dict) -> Iterator[CaseFields]:
    messages = model_messages(Generated, instruction + " JSON 根对象只包含 cases，按顺序逐条输出完整用例。", payload)
    try:
        with model_client() as client:
            reserve_model_request()
            with client.chat.completions.create(
                model=os.getenv("QWEN_MODEL", "qwen-plus"), messages=messages,
                response_format={"type": "json_object"}, stream=True, extra_body={"enable_thinking": False},
            ) as response:
                yield from decode_case_stream(
                    chunk.choices[0].delta.content for chunk in response
                    if chunk.choices and chunk.choices[0].delta.content
                )
    except ValidationError as error:
        raise HTTPException(502, "百炼生成流中断或用例格式校验失败，请重试。") from error
    except OpenAIError as error:
        raise provider_error(error) from error


def generate_cases(text: str, points: list[dict], types: list[str], *, streaming: bool = False) -> Iterator[dict]:
    if mode() == "local":
        yield from islice((template_case(point, kind) for point in points for kind in types), MAX_CASES)
        return

    instruction = (
        "按指定需求点和测试类型生成可人工执行的用例，每个需求点 1–3 条，最多 24 条。"
        "point 必须使用提供的需求编号。setup、data、steps、expected 均应填写，步骤与预期可用换行。"
    )
    emitted = 0
    for index in range(0, len(points), 8):
        group = points[index:index + 8]
        payload = {"requirements": group, "types": types, "source_excerpt": text[:3000]}
        group_cases = stream_model_cases(instruction, payload) if streaming else model_call(Generated, instruction, payload).cases
        ids = {point["id"] for point in group}
        for number, case in enumerate(group_cases, 1):
            if number > 24 or case.point not in ids or case.type not in types or any(not getattr(case, key) for key in FIELDS):
                raise HTTPException(502, "百炼生成的用例含无效需求编号、类型或缺失字段。")
            if emitted < MAX_CASES:
                emitted += 1
                yield case.model_dump()


def generate(text: str, points: list[dict], types: list[str]) -> list[dict]:
    return list(generate_cases(text, points, types))


def ratio(numerator: int, denominator: int) -> float:
    return rounded(Decimal(numerator) * 100 / denominator) if denominator else 0.0


def rounded(number: Decimal) -> float:
    return float(number.quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))


def weighted(scores: list[float]) -> float:
    return rounded(sum(Decimal(str(score)) * weight for score, weight in zip(scores, WEIGHTS)) / 100)


def bigrams(text: str) -> Counter:
    normalized = re.sub(r"[^\w]", "", text.casefold())
    return Counter(normalized[index:index + 2] for index in range(len(normalized) - 1))


def assessment_batches(items, size, review):
    batches = [items[index:index + size] for index in range(0, len(items), size)]
    if len(batches) == 1:
        yield len(items), review(batches[0])
        return
    with ThreadPoolExecutor(max_workers=2) as pool:
        for offset in range(0, len(batches), 2):
            for index, result in enumerate(pool.map(review, batches[offset:offset + 2]), offset + 1):
                yield min(index * size, len(items)), result


def assessment_checks(point_map: dict[str, str]):
    def check(items):
        batch = dict(items)
        result = model_call(
            Checklist, "你是独立验收测试审查员。为输入 requirements 的每个元素输出且仅输出一个 points 元素，"
            "逐字复制该输入的 point_id（如 REQ-11），不要改成列表序号或自行重新编号。仅根据需求原文拆出可分别验证的条件。"
            "明确区分正常行为、拒绝行为、响应提示和状态不变。"
            "原文写明包含或不包含的时间、数值端点时，分别列出精确端点的预期行为；"
            "低于或高于门槛的样例不能代替等于门槛的用例。每项条件保留原文约束，不增添业务规则。",
            {"requirements": [{"point_id": key, "text": text} for key, text in batch.items()]},
        )
        received = {item.point_id: [condition.strip() for condition in item.conditions] for item in result.points}
        if set(received) != set(batch) or len(received) != len(result.points) or any(
            not condition for conditions in received.values() for condition in conditions
        ):
            raise HTTPException(502, "百炼未能为每个需求点生成有效的验收条件。")
        return received

    checks = {}
    total = len(point_map)
    yield {"stage": "requirements", "done": 0, "total": total}
    for done, conditions in assessment_batches(list(point_map.items()), 12, check):
        checks.update(conditions)
        yield {"stage": "requirements", "done": done, "total": total}
    return checks


def grounded_quote(quote: str, text: str) -> bool:
    quote = " ".join(quote.split())
    return bool(quote) and quote in " ".join(text.split())


def cloud_review(linked, checks):
    def review(batch):
        by_id = {case["id"]: case for case in batch}
        expected = {case["id"]: case["point"] for case in batch}
        result = model_call(
            Judgments, "独立审查每条现有用例，不为用例补写测试数据或预期。"
            "输出与输入用例一一对应的 judgment。case_id 逐字复制用例的 id 字段，point_id 逐字复制其 point 字段。"
            "关联错误用 mismatch，其余根据实际覆盖度标 covered 或 partial。"
            "proofs 只列真正验证的验收条件，condition 使用输入的编号。"
            "每项必须有逐字来自前置条件、数据或步骤的 input_quote，以及逐字来自预期结果的 expected_quote。"
            "低于、高于或位于区间内都不能证明精确端点。预期结果给两个不同的可能提示时不给具体提示的证明。"
            "repetitions 查找业务状态、操作、预期行为相同的场景，不受关联需求编号或类型标签限制。"
            "真正不同的边界、触发条件和可观测断言应保留。重复项写 case_id、other_id 及共同触发条件和断言。",
            {"cases": batch, "conditions": {
                key: {str(number): value for number, value in enumerate(checks[key], 1)}
                for key in sorted(set(expected.values()))
            }},
        )
        received = {item.case_id: item.point_id for item in result.judgments}
        if received != expected or len(result.judgments) != len(expected):
            raise HTTPException(502, "百炼评估结果未能与输入用例一一对应。")
        return by_id, result

    judgments = {}
    duplicates = {}
    total = len(linked)
    yield {"stage": "cases", "done": 0, "total": total}
    for done, (by_id, result) in assessment_batches(linked, 20, review):
        for item in result.judgments:
            case = by_id[item.case_id]
            inputs = "\n".join(case.get(name, "") for name in ("setup", "data", "steps"))
            hits = {
                proof.condition for proof in item.proofs
                if proof.condition <= len(checks[item.point_id])
                and grounded_quote(proof.input_quote, inputs)
                and grounded_quote(proof.expected_quote, case["expected"])
            }
            judgments[item.case_id] = (item.verdict, item.reason, hits)
        positions = {identity: order for order, identity in enumerate(by_id)}
        for repetition in result.repetitions:
            a, b = repetition.case_id, repetition.other_id
            if a in by_id and b in by_id and a != b:
                earlier, later = sorted((a, b), key=positions.get)
                duplicates.setdefault(later, (earlier, repetition.reason))
        yield {"stage": "cases", "done": done, "total": total}
    return judgments, duplicates


def arithmetic_issue(expected: str) -> str:
    number = r"\d+(?:\.\d+)?"
    for line in expected.replace("＝", "=").replace("−", "-").splitlines():
        parts = line.split("=")
        for left, right in zip(parts, parts[1:]):
            expression = re.sub(r"\s+", "", left)
            answer = re.match(rf"\s*([+-]?{number})(?![\d.,])", right)
            if answer and re.fullmatch(rf"[+-]?{number}(?:[+-]{number})+", expression):
                value = sum(Decimal(term) for term in re.findall(rf"[+-]?{number}", expression))
                if value != Decimal(answer[1]):
                    return f"预期中的算式 {expression} = {answer[1]} 计算有误，正确结果为 {value:f}。"
    return ""


TIMESTAMP = r"\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?"


def missing_time_boundaries(requirement: str, cases: list[dict]) -> list[str]:
    def normalize(value):
        value = value.replace("T", " ")
        return value + ":00" if len(value) == 16 else value

    required = re.findall(rf"({TIMESTAMP})\s*[（(]不?含[）)]", requirement)
    observed = {normalize(timestamp) for case in cases for field in ("setup", "data")
                for timestamp in re.findall(TIMESTAMP, case.get(field, ""))}
    observed.update(normalize(timestamp) for case in cases for timestamp in re.findall(
        rf"(?:设置|设为|设定|调至|指定|模拟)[^\n。；]{{0,16}}?({TIMESTAMP})", case.get("steps", "")
    ))
    return [timestamp for timestamp in required if normalize(timestamp) not in observed]


def assessment_events(cases: list[dict], points: list[dict]):
    point_map = {point["id"]: point["text"] for point in points}
    linked = [case for case in cases if case["point"] in point_map]
    mode_name = mode()
    checks = {}
    judgments = {}
    semantic_duplicates = {}
    if mode_name == "cloud" and linked:
        checks = yield from assessment_checks({key: point_map[key] for key in dict.fromkeys(case["point"] for case in linked)})
        judgments, semantic_duplicates = yield from cloud_review(linked, checks)
    else:
        for case in linked:
            requirement = point_map[case["point"]]
            full = bool(case["steps"] and case["expected"] and requirement in case["steps"] and requirement in case["expected"])
            judgments[case["id"]] = (
                "covered" if full else "partial",
                "本地规则匹配到需求原文。" if full else "本地模式需要步骤和预期结果分别包含需求原文，语义判定需使用百炼模式。",
                set(),
            )

    yield {"stage": "scoring"}
    issues = []
    coverage = {}
    observed_checks = {}
    observed_cases = {}
    complete = traceable = standard = duplicates = 0
    signatures = []
    for case in cases:
        identity = case["id"]
        point = case["point"]
        missing = [label for name, label in FIELDS.items() if not case.get(name, "").strip()]
        math_error = arithmetic_issue(case["expected"])
        if missing:
            issues.append(issue(identity, 1, "缺少执行信息", "待补充：" + "、".join(missing)))
        if math_error:
            issues.append(issue(identity, 1, "预期金额计算有误", math_error))
        if not missing and not math_error:
            complete += 1
        verdict, reason, hits = judgments.get(identity, ("mismatch", "用例未关联有效需求点。", set()))
        if verdict == "mismatch":
            issues.append(issue(identity, 2, "需求关联需要修正", reason))
        else:
            traceable += 1
        if verdict != "mismatch":
            credible = not math_error and bool(case["steps"].strip() and case["expected"].strip())
            is_covered = credible and (bool(hits) if mode_name == "cloud" else verdict == "covered")
            if credible:
                observed_checks.setdefault(point, set()).update(hits)
                observed_cases.setdefault(point, []).append(case)
            coverage.setdefault(point, []).append({"caseId": identity, "covered": is_covered, "reason": reason})
        if re.fullmatch(r"TC-\d{3,}", identity) and (not case["steps"] or len(case["steps"].strip()) >= 4):
            standard += 1
        else:
            issues.append(issue(identity, 3, "格式需核对", "请检查用例编号及操作步骤的表述。"))
        signature = bigrams(case["title"])
        count = sum(signature.values())
        similar = next((other for other, kind, requirement, sig, size in signatures
                        if case["type"] == kind and point == requirement and count + size
                        and 2 * sum((signature & sig).values()) / (count + size) >= 0.85), None)
        if identity in semantic_duplicates:
            earlier, explanation = semantic_duplicates[identity]
            duplicates += 1
            issues.append(issue(identity, 4, "疑似重复用例", f"与 {earlier} 验证同一场景。{explanation}", [earlier]))
        elif similar:
            duplicates += 1
            issues.append(issue(identity, 4, "疑似重复用例", f"与 {similar} 的标题相似度达到 85%。", [similar]))
        signatures.append((identity, case["type"], point, signature, count))

    outcomes = []
    for point in points:
        key = point["id"]
        evidence = coverage.get(key, [])
        unsatisfied = [condition for index, condition in enumerate(checks.get(key, []), 1)
                       if index not in observed_checks.get(key, set())]
        boundaries = missing_time_boundaries(point["text"], observed_cases.get(key, []))
        covered = any(item["covered"] for item in evidence) and not unsatisfied and not boundaries
        outcomes.append({**point, "covered": covered, "evidence": evidence,
                         "missingConditions": unsatisfied + ["精确时间端点 " + timestamp for timestamp in boundaries]})
        if not covered:
            missing = []
            if boundaries:
                missing.append("缺少精确时间端点：" + "、".join(boundaries))
            if unsatisfied:
                missing.append("缺少验证证据：" + "；".join(unsatisfied))
            detail = "。".join(missing) or "；".join(item["reason"] for item in evidence[:3]) or "暂无能验证该需求点的关联用例。"
            issues.append(issue(key, 0, "需求点覆盖不足", detail))
    covered = sum(item["covered"] for item in outcomes)
    count = len(cases)
    scores = [ratio(covered, len(points)), ratio(complete, count), ratio(traceable, count),
              ratio(standard, count), ratio(count - duplicates, count)]
    return {"scores": scores, "score": weighted(scores), "weights": list(WEIGHTS), "covered": covered,
            "pointsCount": len(points), "caseCount": count, "coverage": outcomes, "issues": issues,
            "mode": mode_name, "model": os.getenv("QWEN_MODEL", "qwen-plus") if mode_name == "cloud" else None,
            "ruleset": RULESET, "time": stamp(now())}


def assess(cases: list[dict], points: list[dict]) -> dict:
    events = assessment_events(cases, points)
    while True:
        try:
            next(events)
        except StopIteration as completed:
            return completed.value


def issue(identity, dimension, title, detail, related=None):
    return {"id": identity, "dimension": dimension, "title": title, "detail": detail, "related": related or []}


def propose(cases: list[dict], points: list[dict], report: dict, types: list[str]) -> list[dict]:
    if not report["issues"]:
        return []
    point_map = {point["id"]: point for point in points}
    by_id = {case["id"]: case for case in cases}
    if mode() == "cloud":
        selected_issues = report["issues"][:20]
        targets = {item["id"] for item in selected_issues} | {related for item in selected_issues for related in item["related"]}
        targets |= {case["id"] for case in cases if case["point"] in targets}
        response = model_call(
            Proposals, "针对输入问题给可独立采纳的建议。add 必须提供完整 case，target 为空；"
            "modify 提供 target 和替换后的完整 case；remove 提供待删 target，case 为 null。"
            "关联编号须存在。一个已有用例最多操作一次。",
            {"cases": [case for case in cases if case["id"] in targets][:30], "points": points, "issues": selected_issues, "types": types},
        )
        proposals = [proposal.model_dump() for proposal in response.suggestions]
    else:
        proposals = []
        targeted = set()
        for problem in report["issues"]:
            identity = problem["id"]
            if identity in targeted:
                continue
            targeted.add(identity)
            if problem["dimension"] == 0:
                proposals.append({"kind": "add", "target": "", "case": template_case(point_map[identity], types[0]), "reason": problem["detail"]})
            elif problem["dimension"] == 4:
                proposals.append({"kind": "remove", "target": identity, "case": None, "reason": problem["detail"]})
            elif problem["dimension"] == 1 and by_id[identity]["point"] in point_map:
                source = by_id[identity]
                sample = template_case(point_map[source["point"]], source["type"])
                changed = {key: source.get(key) or value for key, value in sample.items()}
                proposals.append({"kind": "modify", "target": identity, "case": changed, "reason": problem["detail"]})
    result = []
    touched = set()
    for proposal in proposals[:30]:
        kind, target, case = proposal["kind"], proposal["target"], proposal["case"]
        if (kind != "add" and (target not in by_id or target in touched)) or (kind == "add" and target):
            raise HTTPException(502, "优化建议包含未知或重复的用例编号。")
        if (kind == "remove" and case is not None) or (
            kind != "remove" and (case is None or case["point"] not in point_map
                                  or (case["type"] not in types and (not target or case["type"] != by_id[target]["type"])))
        ):
            raise HTTPException(502, "优化建议包含无效用例或需求关联。")
        if target:
            touched.add(target)
        result.append({
            **proposal, "id": f"SUG-{len(result) + 1:02}", "before": by_id.get(target),
            "case": CaseFields.model_validate(case).model_dump() if case else None,
        })
    return result
