from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, model_validator

MAX_POINTS = 60
MAX_CASES = 180
MAX_TEXT = 30_000
MAX_SUITE_TITLE = 24

Short = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
SuiteTitle = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_SUITE_TITLE)]
Notes = Annotated[str, StringConstraints(strip_whitespace=True, max_length=3_000)]
Account = Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120, pattern=r"^[a-zA-Z0-9._@+-]+$")]
TextInput = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_TEXT)]
CaseType = Literal["功能", "边界", "异常", "安全", "性能"]
Role = Literal["manager", "tester"]


class Credentials(BaseModel):
    account: Account
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    inviteCode: str = Field(default="", max_length=256)


class ProjectIn(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    description: Notes = ""


class RoleIn(BaseModel):
    role: Role


class MemberIn(RoleIn):
    account: Account


class AnalyzeIn(BaseModel):
    text: TextInput


class Point(BaseModel):
    id: str = Field(pattern=r"^REQ-[0-9]{2,4}$")
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1200)]


class GenerateIn(AnalyzeIn):
    title: SuiteTitle
    source: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)] = "粘贴文本需求"
    points: list[Point] = Field(min_length=1, max_length=MAX_POINTS)
    types: list[CaseType] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def unique(self):
        if len({point.id for point in self.points}) != len(self.points) or len(set(self.types)) != len(self.types):
            raise ValueError("需求编号与测试类型必须唯一")
        return self


class CaseFields(BaseModel):
    title: Short
    type: CaseType
    point: str = Field(default="", pattern=r"^(REQ-[0-9]{2,4})?$")
    setup: Notes = ""
    data: Notes = ""
    steps: Notes = ""
    expected: Notes = ""


class EditIn(CaseFields):
    revision: int = Field(ge=1)


class RevisionIn(BaseModel):
    revision: int = Field(ge=1)


class RenameSuiteIn(BaseModel):
    title: SuiteTitle


class ApplyIn(BaseModel):
    accepted: list[str] = Field(min_length=1, max_length=30)
