# URL Risk Lab

[![CI](https://github.com/van0821/url-risk-lab/actions/workflows/ci.yml/badge.svg)](https://github.com/van0821/url-risk-lab/actions/workflows/ci.yml)

一个用于学习 AI 恶意网址检测的零基础项目。`v1.0` 已完成 URL 规范化、30 个 URL 文本特征、RandomForest 离线训练与评估、命令行预测、FastAPI + PostgreSQL 后端、React + TypeScript 前端、输入与访问限制、结构化审计日志、GitHub Actions CI，以及 Nginx 反向代理下的本地三容器 Docker Compose 部署。浏览器可以提交 URL、展示风险结果、分页查看历史并打开单条详情。

项目只分析 URL 文本，不访问、点击或执行待检测网站。

## 10 分钟快速入口

- 了解项目定位、模型边界和工程证据：[Day 28 项目总结](docs/day28_project_summary.md)
- 先读架构、数据流、威胁模型和已知限制：[Day 27 项目文档](docs/day27_architecture_and_threat_model.md)
- 本地启动：按[环境要求](#环境要求)准备环境，再执行 [Docker Compose 一键启动](#docker-compose-一键启动day-26)
- 安全与能力边界见[安全边界](#安全边界)

最短验收流程是：准备 `.env` -> 执行 `docker compose up -d --build` -> 用 `docker compose ps` 确认 API 和 PostgreSQL 为 `healthy` -> 访问 `http://127.0.0.1:8080/` 提交一条 URL。

## 当前功能

### FastAPI 接口

- `GET /health`：检查 API 服务是否正在运行。
- `GET /api/ping`：返回固定的 JSON 响应，用于验证接口连通性。
- `GET /docs`：打开 FastAPI 自动生成的 Swagger UI。
- `POST /api/scan`：接收 URL 文本，完成规范化、真实模型预测，并把扫描记录保存到 PostgreSQL。
- `GET /api/scans?limit=2&offset=0`：从 PostgreSQL 分页查询扫描历史，按时间倒序返回。
- `GET /api/scans/{scan_id}`：查询单条扫描详情；记录不存在时返回 `404`。

`risk_score` 和 `label_result` 来自当前模型。模型输出只是当前项目和当前数据分布下的预测，不代表真实世界中的安全结论。

### React 前端

- 输入 HTTP/HTTPS URL 并完成本地格式校验。
- 调用真实 `POST /api/scan`，展示风险分数、标签、置信度和关键特征。
- 展示加载、空数据、超时、网络失败和渲染异常状态。
- 分页查询扫描历史，并查看单条扫描详情。
- 在 `640px` 以下将历史表格转换为移动端卡片布局。

### 扫描数据流

```text
URL 请求
-> Pydantic 请求结构校验
-> URL 业务校验与规范化
-> 提取 30 个 URL-only 特征
-> RandomForest 输出钓鱼概率
-> 按阈值生成 label_result
-> 保存扫描记录到 PostgreSQL
-> 返回统一 JSON 响应
```

### 离线模型与 CLI

- 30 个只依赖 URL 文本的数值特征。
- 100 棵决策树组成的 RandomForest 分类器。
- validation 集选择阈值，test 集只进行最终评估。
- CLI 输出模型总体重要特征、钓鱼概率和预测标签。
- URL 规范化逻辑由 API 和 CLI 共享。

## 扫描接口

### 请求

```text
POST /api/scan
Content-Type: application/json
```

```json
{
  "url": "https://www.example.com/"
}
```

`url` 是必填字符串。缺少该字段时，FastAPI 在进入业务函数前返回 `422`。

### 成功响应

状态码：`200`

```json
{
  "scan_id": "scan-850682bafc69454d867103990772b2d6",
  "url_raw": "https://www.example.com/",
  "url_canonical": "https://www.example.com/",
  "risk_score": 0.004339,
  "label_result": "normal",
  "request_source": "api",
  "model_version": "day06-random-forest-v1",
  "created_at": "2026-11-24T12:43:11.343120+00:00"
}
```

字段含义：

- `scan_id`：扫描记录的唯一主键。
- `url_raw`：原样保留客户端提交的 URL。
- `url_canonical`：规范化后的 URL。
- `risk_score`：当前模型输出的钓鱼概率，范围为 0 到 1，不代表经真实世界验证的结论。
- `label_result`：根据模型概率和 `0.1` 阈值生成的 `normal` 或 `phishing` 标签。
- `request_source`：请求来源，当前取值为 `api` 或 `cli`。
- `model_version`：当前使用模型的版本。
- `created_at`：扫描记录写入数据库的时间，使用带 UTC 偏移的 ISO 8601 格式；浏览器负责转换为用户本地时间。

### URL 规范化规则

- 协议和主机名转为小写。
- 删除 HTTP 默认端口 `80` 和 HTTPS 默认端口 `443`。
- 保留非默认端口，例如 `8443`。
- 空路径统一为 `/`。
- 保留路径和查询参数。
- 删除不会发送给服务器的片段，例如 `#top`。

### 错误码

- `400`：协议不是 HTTP/HTTPS、URL 缺少域名、端口无法解析，或 `Content-Length` 不是合法数字。
- `404`：请求的路径不存在，或指定的扫描记录不存在。
- `413`：整个 HTTP 请求体超过 16 KiB。
- `422`：请求体缺少 `url`、URL 超过 2048 个字符，或 `limit` 的类型、范围不合法。
- `429`：同一客户端在 60 秒窗口内超过 5 次扫描请求。
- `503`：数据库连接或查询失败，服务当前无法完成请求。
- `500`：服务端发生未处理异常。客户端输入错误不应使用该状态码。

### 输入与访问限制

- `POST /api/scan` 的 `url` 字段最多 2048 个字符。
- 通过 `Content-Length` 检查整个 HTTP 请求体，超过 16 KiB 时返回 `413`。
- `POST /api/scan` 按客户端 IP 限流：60 秒内最多 5 次，超限返回 `429` 和 `Retry-After`。
- 开发模式 CORS 白名单只允许 Vite 前端来源 `http://127.0.0.1:5173`；Compose 部署通过同源 Nginx `/api/` 反向代理访问后端。

## 历史接口

```text
GET /api/scans?limit=2&offset=0
```

- `limit` 是查询参数。
- 默认值为 `2`。
- 合法范围是 `1` 到 `10`。
- `offset` 表示先跳过的记录数，不能小于 `0`。
- 返回数组，数组中的记录数量由 `limit` 决定。
- 结果按 `created_at DESC, scan_id DESC` 稳定倒序。

```powershell
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:8000/api/scans?limit=1'
```

查询单条详情：

```powershell
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:8000/api/scans/{scan_id}'
```

把 `{scan_id}` 替换为历史列表中真实返回的 ID。

## CLI 离线预测

先进入项目根目录：

```powershell
cd D:\sentilab\day1
```

使用已经训练好的模型预测一条 URL：

```powershell
.\.venv\Scripts\python.exe -m scripts.day07_predict --url "https://www.example.com/"
```

输出包含：

- 模型总体重要性最高的 5 个特征。
- 这些特征在当前 URL 中的实际值。
- 模型输出的钓鱼概率。
- 根据阈值得到的预测标签。

当前阈值来自 validation 集：

```text
钓鱼概率 >= 0.1：疑似钓鱼
钓鱼概率 < 0.1：正常
```

阈值不是通用安全标准，而是当前项目在“优先减少漏报”目标下作出的选择。降低阈值通常会增加钓鱼命中，也可能增加误报；提高阈值则相反。

## 模型说明

| 项目 | 当前内容 |
| --- | --- |
| 数据量 | 234,687 条规范化 URL |
| 特征数量 | 30 个 URL-only 数值特征 |
| 模型 | `RandomForestClassifier` |
| 树数量 | 100 |
| 随机种子 | 42 |
| 判断阈值 | 0.1 |

test 集当前指标：

| 指标 | 数值 |
| --- | ---: |
| Accuracy | 0.994469 |
| Precision | 0.993553 |
| Recall | 0.994205 |
| F1 | 0.993879 |
| PR-AUC | 0.998132 |
| 误报率 | 0.5314% |
| 漏报率 | 0.5795% |

这些指标来自当前固定数据集，不能解释为“模型在真实世界中准确率超过 99%”。

## 环境要求

- Python 3.13.1
- Git
- PowerShell
- Docker Desktop（使用容器化 PostgreSQL 和 API 时）
- Docker Compose v2+

Python 包版本记录在 `requirements.txt` 中：

```text
fastapi==0.115.12
uvicorn[standard]==0.34.2
pytest==9.2.0
httpx==0.28.1
pandas==3.1.0
tldextract==5.4.0
scikit-learn==1.7.2
SQLAlchemy==2.1.9
psycopg[binary]==3.3.9
python-dotenv==1.2.4
```

## Docker Compose 一键启动（Day 26）

前置条件：Docker Desktop 已启动。

首次使用时，根据模板创建本地环境文件，并把占位密码替换为本地开发密码：

```powershell
Copy-Item .env.example .env
```

如果 `.env` 已存在，不要覆盖它。

构建并启动前端、API 和 PostgreSQL：

```powershell
docker compose up -d --build
```

检查三个服务的状态。PostgreSQL 和 API 应显示 `healthy`：

```powershell
docker compose ps
```

当前 Compose 将 PostgreSQL 容器的 `5432` 端口映射到宿主机 `127.0.0.1:55432`，容器内的 API 仍通过服务名访问 `postgres:5432`。使用宿主机上的数据库工具连接时，请填写 `127.0.0.1:55432`。如果 Windows 提示 `5432` 端口被保留或拒绝访问，可用下面的命令确认端口保留范围：

```powershell
netsh interface ipv4 show excludedportrange protocol=tcp
```

浏览器访问统一前端入口：

```text
http://127.0.0.1:8080/
```

Nginx 会返回 React 构建后的静态页面，并把浏览器发往 `/api/...` 的请求转发到内部 `api:8000`。因此页面不需要写死后端地址。

直接检查 API 健康状态：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health'
```

通过 Nginx 检查反向代理：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8080/api/ping'
```

查看 API 日志：

```powershell
docker compose logs -f api
```

验证重启恢复：

```powershell
docker compose down
docker compose up -d
```

`docker compose down` 会删除容器和网络，但保留数据库命名卷。重新启动后，原有扫描历史仍应存在。

## 结构化日志与隐私（Day 23）

每次 HTTP 请求由服务端生成 `request_id`，并通过响应头 `X-Request-ID` 返回。它与日志中的 `request_id` 相同，可用于关联一次请求。

扫描成功日志示例：

```json
{
  "timestamp": "2026-12-09T02:53:37.075164+00:00",
  "event": "scan_completed",
  "request_id": "req-e8073c637f1a48fea69cc1af34ea7dac",
  "scan_id": "scan-6d5fd5c092c64655bc679626a632b353",
  "status_code": 200,
  "label_result": "phishing",
  "risk_score": 1.0,
  "request_source": "api",
  "model_version": "day06-random-forest-v1",
  "duration_ms": 39
}
```

扫描失败日志示例：

```json
{
  "timestamp": "2026-12-09T02:53:37.205202+00:00",
  "event": "scan_failed",
  "request_id": "req-c591a68af09247b08d2ba281d8ef598e",
  "status_code": 400,
  "error_type": "invalid_url",
  "duration_ms": 0
}
```

日志只记录定位事件所需的元数据，不记录 `url_raw`、`url_canonical`、密码、Token、`Authorization` 或 `Cookie`。异常原文也不直接写入日志，因为它未来可能包含用户输入或数据库内部信息。

停止并移除容器与网络，但保留命名卷中的数据：

```powershell
docker compose down
```

不要随意执行 `docker compose down -v`，该命令会删除数据库命名卷。

## 启动项目

进入项目根目录：

```powershell
cd D:\sentilab\day1
```

创建并激活虚拟环境：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

如果 PowerShell 禁止执行激活脚本，可以先为当前终端临时放开权限：

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

安装依赖：

```powershell
python -m pip install -r requirements.txt
```

启动开发服务器：

```powershell
python -m uvicorn app.main:app --reload
```

服务启动后访问：

- Swagger UI: <http://127.0.0.1:8000/docs>
- 健康检查: <http://127.0.0.1:8000/health>
- Ping 接口: <http://127.0.0.1:8000/api/ping>

停止服务器时，在运行服务器的终端按 `Ctrl+C`。

再打开一个新终端启动前端：

```powershell
cd D:\sentilab\day1\frontend
npm ci
npm run dev -- --host 127.0.0.1
```

浏览器访问：

- 前端页面: <http://127.0.0.1:5173/>

后端 CORS 当前只允许精确来源 `http://127.0.0.1:5173`。不要使用 `localhost:5173` 代替，因为协议、主机和端口共同决定来源。

## PowerShell 调用示例

扫描 URL：

```powershell
$body = '{"url":"https://www.example.com/"}'

Invoke-RestMethod `
  -Method Post `
  -Uri 'http://127.0.0.1:8000/api/scan' `
  -ContentType 'application/json' `
  -Body $body
```

查询一条历史记录：

```powershell
Invoke-RestMethod `
  -Method Get `
  -Uri 'http://127.0.0.1:8000/api/scans?limit=1'
```

## 运行测试

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider
```

当前实际结果：

```text
54 passed, 1 warning
```

警告来自 `starlette.testclient` 对 `anyio.abc.BlockingPortal` 的第三方弃用提示，不影响测试结果。

当前测试覆盖：

- 健康检查和 Ping 接口。
- 每次响应返回 `X-Request-ID`，成功和失败扫描输出不含敏感信息的 JSON 日志。
- 扫描请求结构、非法协议、非法端口和 URL 规范化。
- 2048 字符 URL 边界、16 KiB 请求体、CORS 允许/拒绝来源和 5 次/60 秒限流。
- 真实模型预测结果和重复输入的数值稳定性。
- PostgreSQL 扫描记录保存、事务顺序、提交失败回滚和数据库异常处理。
- 历史列表分页、稳定倒序、详情查询、`404` 和 `503`。
- 历史时间在 API 中带有明确的 UTC 偏移。
- 30 个 URL 特征、IP/编码协议特征和路径边界。
- CLI 成功输出，以及非法 URL 的非零退出行为。
- 数据库连接配置和模型特征数量契约。

## 项目结构

```text
day1/
|-- app/
|   |-- __init__.py
|   |-- audit.py
|   |-- database.py
|   |-- main.py
|   |-- model_loader.py
|   |-- models.py
|   |-- prediction_service.py
|   |-- scan_repository.py
|   |-- scan_service.py
|   |-- schemas.py
|   `-- url_utils.py
|-- docker/
|   `-- initdb/
|       `-- 01_create_scans.sql
|-- models/
|   `-- day06/
|       `-- random_forest.joblib
|-- docs/
|   |-- day08_database_design.md
|   |-- day27_architecture_and_threat_model.md
|   `-- day28_project_summary.md
|-- frontend/
|   |-- .dockerignore
|   |-- Dockerfile
|   |-- nginx.conf
|   |-- src/
|   |   |-- types/
|   |   |   `-- scan.ts
|   |   |-- App.tsx
|   |   |-- ErrorBoundary.tsx
|   |   |-- ScanResultCard.tsx
|   |   `-- main.tsx
|   |-- package.json
|   `-- vite.config.ts
|-- reports/
|   `-- day06/
|       |-- metrics.json
|       `-- model_report.md
|-- scripts/
|   |-- day05_clean.py
|   |-- day05_inspect.py
|   |-- day06_build_features.py
|   |-- day06_features.py
|   |-- day06_train.py
|   |-- day09_orm_demo.py
|   `-- day07_predict.py
|-- test/
|   |-- conftest.py
|   |-- test_day3.py
|   |-- test_day23_logging.py
|   |-- test_day06_features.py
|   |-- test_day07_cli.py
|   |-- test_day10_database.py
|   |-- test_day10_prediction.py
|   |-- test_day11_history.py
|   |-- test_day12_health.py
|   |-- test_day12_repository.py
|   `-- test_url_utils.py
|-- .dockerignore
|-- .env.example
|-- .gitignore
|-- compose.yaml
|-- Dockerfile
|-- README.md
`-- requirements.txt
```

`app/main.py` 是当前的服务入口。`app.main:app` 的含义是：在 `app` 包中找到 `main.py`，再使用其中名为 `app` 的 FastAPI 对象。

`app/url_utils.py` 是 API 和 CLI 共用的 URL 规范化入口。`scripts/day07_predict.py` 是离线命令行预测入口。

`app/scan_service.py` 负责扫描业务编排，`app/prediction_service.py` 负责特征与模型预测，`app/scan_repository.py` 负责数据库读写。

## 安全边界

- 当前只接收并规范化 URL 文本，不访问该网站。
- 不执行网页中的脚本，也不点击可疑链接。
- FastAPI `/api/scan` 使用当前项目训练的真实 RandomForest，但模型输出不代表真实世界安全结论。
- `risk_score=1.0` 也只表示模型给出极高钓鱼分数，不表示网站已经过真实性验证。
- 手工验收时 `https://example.com/` 被当前模型判为钓鱼，说明误报和训练集偏差仍然存在。
- 训练数据存在明显采集偏差：正常样本均使用 HTTPS 和 `www.`，HTTP 样本均标为钓鱼。
- 模型可能依赖 `has_https`、`starts_with_www` 等捷径特征，真实泛化能力尚未通过独立数据验证。
- 特征重要性表示模型总体使用程度，不是单条 URL 的因果解释。
- `joblib.load()` 只应加载自己生成或明确可信的模型文件。
- CORS 白名单是浏览器侧策略，不能替代身份认证，也不能阻止脚本直接请求 API。
- 当前请求体大小限制依赖 `Content-Length`；生产环境还应在反向代理或 ASGI 流式层限制分块请求体。
- 当前限流计数保存在单个 Python 进程内，服务重启会清空；多进程部署需要 Redis 或网关级共享限流。
- 当前审计事件写入应用日志，尚未接入独立、不可篡改的审计存储、集中检索、日志轮转和保留期限策略。
- 413、429 等未进入扫描业务层的拒绝事件目前只返回 `X-Request-ID`，尚未写入审计日志。
- PostgreSQL、Docker Compose、Nginx 反向代理、后端接口和 React 前端已接入，并完成本地三容器启动、健康检查和数据库卷重启持久化验收。
- CI 已通过 GitHub Actions 运行后端测试、前端 lint 和 build。
- 尚未完成公网服务器部署、域名与 TLS、生产环境备份恢复、数据库迁移和跨实例限流。
- 当前自动化测试主要使用假 Session 或服务替身，真实 PostgreSQL 写读仍以手工集成验收为主。
- `.venv` 是本地生成的虚拟环境，不提交到 Git。
- 依赖通过 `requirements.txt` 重建。
