# QwenQA

基于 Qwen 的 Web 测试用例生成与质量评估系统。产品范围见 [PRD.md](PRD.md)，视觉参考见 [Stitch 原型目录](ui/stitch_ui_prototype_design_screens/)。

## 本地启动

在项目根目录用 PowerShell 执行以下命令。

~~~powershell
npm --prefix frontend ci
npm --prefix frontend run build
Set-Location backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

打开 [系统首页](http://127.0.0.1:8000/) 后注册账号、登录并创建项目。项目创建者自动成为该项目的管理者。[接口文档](http://127.0.0.1:8000/docs) 和前端由同一个 FastAPI 服务提供。

本地默认在后端目录使用 SQLite。没有配置百炼 Key 时，需求提取、生成和评估使用可重复的本地规则演示，报告会标明评估方式。[Stitch 预览](http://127.0.0.1:8000/?demo=1#/dashboard) 可独立查看。

开发时可以在另一个终端从项目根目录运行 npm --prefix frontend run dev。Vite 将 API 请求转发给本地 FastAPI。

## 接入 MySQL 和百炼

先创建使用 utf8mb4 的空 MySQL 数据库和专用账号。以下配置在启动 FastAPI 的同一个终端设置，连接字符串内的特殊字符需要进行 URL 编码。

~~~powershell
$env:DATABASE_URL = 'mysql+pymysql://数据库账号:密码@127.0.0.1:3306/qwenqa?charset=utf8mb4'
$env:QWEN_MODE = 'cloud'
$env:QWEN_MODEL = 'qwen-plus'
# 在服务器环境中设置 DASHSCOPE_API_KEY。
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
~~~

| 环境变量 | 默认值与用途 |
| --- | --- |
| DATABASE_URL | sqlite:///./qwenqa.sqlite3。服务器使用 MySQL 连接字符串并先执行 Alembic 迁移 |
| DASHSCOPE_API_KEY | 百炼 API Key，仅供后端进程读取 |
| QWEN_BASE_URL | https://dashscope.aliyuncs.com/compatible-mode/v1，按百炼账号所属地域设置 |
| QWEN_MODE | auto，有 Key 时调用百炼。可固定为 cloud 或 local |
| QWEN_MODEL | qwen-plus，通过百炼的 OpenAI 兼容接口请求 JSON，由后端验证字段和类型 |
| COOKIE_SECURE | 本机使用默认值。经 HTTPS 对外提供服务时设置为 1 |
| APP_PUBLIC_ORIGIN | 上线时填用户访问的 HTTPS 地址，例如 `https://qwenqa.example.com`。启用域名检查、Secure Cookie 和写请求来源检查，并关闭交互式 API 文档 |
| REGISTRATION_INVITE_CODE | 配置后仅持有效邀请码的用户可注册。生产环境留空时关闭注册。使用至少 24 字符的随机邀请码 |
| QWEN_DAILY_REQUEST_LIMIT | 全站百炼请求的每日上限。生产默认 300 次，按 UTC 日期计算。同一数据库的所有后端进程共享计数。本地默认 0，表示不启用额度 |

本地也可以从 backend/.env.example 复制一份 backend/.env，再在本地编辑它。FastAPI 启动时读取该文件，已设置的进程环境变量优先。backend/.env 已加入忽略规则。

## 服务器部署

以下以 Linux、同机 Nginx 和 MySQL 为例。准备项目目录、已指向服务器的域名、该域名的 TLS 证书，以及可访问的 MySQL 数据库。在服务端配置 `DATABASE_URL`、`APP_PUBLIC_ORIGIN`、`QWEN_MODE=cloud` 和百炼凭证。使用独立的 MySQL 应用账号并限制数据库的网络访问。在项目根目录构建前端，再从后端目录应用迁移。

首次为团队开通账号前，使用密码管理器生成高强度随机邀请码，或在受信环境运行 `python -c "import secrets; print(secrets.token_urlsafe(32))"` 生成。将邀请码交给需要注册的人。注册结束后可以清空邀请码并重启服务，已有账号仍可登录。新注册的生产账号密码至少 15 个字符。

~~~bash
npm --prefix frontend ci
npm --prefix frontend run build
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install 'pip>=26.2,<27'
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m alembic upgrade head
.venv/bin/python -m uvicorn app.main:app --host 127.0.0.1 --port 8001 --proxy-headers --forwarded-allow-ips 127.0.0.1
~~~

使用 systemd 或主机已有的进程管理器，以后端目录为工作目录，使用专用非 root 账号常驻运行上面的 Uvicorn 命令。对公网开放 Nginx 的 80 和 443 端口。替换 Nginx 示例中的域名和证书路径，在 `http` 配置中加载该文件，通过 `nginx -t` 后重载。示例关闭 API 响应缓冲，用例可在生成过程中逐条显示。代理覆盖客户端转发地址，上游 FastAPI 只信任同机代理。如果前面还有 CDN 或负载均衡，请先按服务商提供的可信网段配置 Nginx 的真实客户端地址。 [Nginx 示例](deploy/nginx.conf)

发布前备份目标 MySQL，并验证恢复路径。若需要保留当前本地工作稿和版本，先安排 SQLite 到 MySQL 的数据转换和抽样核对。Alembic 步骤负责建立或升级目标表结构。

发布后从外部网络访问 `/api/ready`，确认返回 200，再用测试账号走一遍登录、生成、评估和导出。观察首条用例出现时间、服务日志和百炼用量。Nginx 在各代理进程间共享按 IP 的 API 请求速率限制。百炼并行数上限为每个后端进程 4，应用会在发请求前扣减全站每日次数，达到上限后停止调用。请求次数和实际费用会随输入、输出及模型变化，请另外在百炼设置费用预算和告警。

百炼 API Key 和数据库密码由服务器进程的环境变量或仅服务账号可读的配置文件提供。已在聊天或其他渠道暴露的百炼 Key 需要在控制台轮换。可为新 Key 限制可调用的模型和服务器出口 IP。 [阿里云 API Key 管理](https://www.alibabacloud.com/help/en/model-studio/get-api-key)

## 数据与评估

- Word 和文字版 PDF 单文件限 10 MB，PDF 最多 80 页，解析文本最多 30,000 字。服务在核验项目权限后解析上传，每个后端进程最多同时处理两个文档。需求点最多 60 个，每个用例集最多 180 条用例。
- 五维权重为覆盖率 30%、完整性 25%、可追溯性 20%、规范性 15%、冗余度 10%。百炼模式把每个需求点拆成验收条件，以用例输入和预期的原文片段核对证据。各条件都得到验证才计为覆盖。明确包含或排除的时间端点单独检查。本地模式采用严格的文字匹配。
- 完整性检查执行字段及预期里可直接核验的数字加减式。可追溯性检查有效关联及语义匹配。规范性检查编号及步骤，冗余度比较标题相似度，并在百炼模式复核跨需求点的重复业务场景。
- 只应用已采纳的建议，复评成功后创建正式版本。工作稿被并发修改时，接口返回冲突，用户可以重新载入后再操作。
- Excel 下载为 .xlsx，质量报告下载为 .pdf。优化版本的 PDF 附带本次优化依据的评分对比。

## 验证

在 backend 目录运行以下命令。

~~~powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m tests.benchmark_projects
~~~

集成测试在临时 SQLite 数据库运行，覆盖登录、成员权限、Word／PDF 解析、上传与请求上限、数据库不可用、编辑冲突、五维评估、部分采纳与复评、重复提交及文件导出。百炼语义评估使用模拟的模型响应。项目列表基准以 20 个项目、60 个用例集、120 个正式版本为样本，输出 SQL 数量和本地延迟。

新增页面图标后，从 `frontend` 目录运行 `uv run --no-project --with "fonttools[woff]" python scripts/subset_icons.py` 更新图标字体，再构建前端。
