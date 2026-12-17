# URL Risk Lab 项目文档（Day 27）

> 目标：让第一次接触项目的人，先理解系统边界和主要链路，再按步骤完成本地验证。

## 一、项目定位与安全边界

URL Risk Lab 是一个用于学习 AI 恶意网址检测的本地项目。它接收用户输入的 URL 文本，提取 30 个只依赖 URL 文本的特征，由 RandomForest 输出钓鱼概率，并把扫描记录保存到 PostgreSQL。

当前边界：

- 只分析 URL 字符串，不访问、点击、请求或执行待检测网站。
- 模型输出是当前数据集分布下的预测，不是对真实网站的最终安全结论。
- 当前版本用于本地学习和演示，不是面向公网的 production 部署。
- 前端校验用于改善输入体验，后端校验才是数据进入业务逻辑前的安全要求。

## 二、系统架构

```mermaid
flowchart LR
    B["浏览器<br/>Docker 外部"]
    N["frontend 容器<br/>Nginx :80"]
    A["api 容器<br/>FastAPI :8000"]
    M["RandomForest 模型<br/>打入 API 镜像并在启动时加载"]
    P["postgres 容器<br/>PostgreSQL :5432"]
    V[("命名卷<br/>sentilab_pgdata")]

    B -->|"HTTP :8080"| N
    N -->|"/api 反向代理到 api:8000"| A
    A -.->|"启动时加载"| M
    A -->|"SQLAlchemy / postgres:5432"| P
    P -->|"数据文件持久化"| V
```

### 组件职责

| 组件 | 所在位置 | 职责 |
| --- | --- | --- |
| 浏览器 | Docker 外部 | 展示 React 页面，完成基础格式检查，发送 HTTP 请求 |
| Nginx（`frontend`） | 前端容器 | 提供 React 静态文件，把 `/api/...` 转发到 `api:8000` |
| FastAPI（`api`） | API 容器 | 校验请求、规范化 URL、提取特征、调用模型、读写数据库 |
| RandomForest | API 容器内部 | 启动时从模型文件加载，根据特征输出钓鱼概率 |
| PostgreSQL（`postgres`） | 数据库容器 | 保存扫描记录，供历史列表和详情查询使用 |
| `sentilab_pgdata` | 命名卷 | 在容器重建后保留数据库文件 |

### 当前端口边界

| 宿主机端口 | 对应服务 | 当前用途 | 目标边界 |
| --- | --- | --- | --- |
| `8080` | Nginx `80` | 浏览器统一入口 | 公网部署时只应对外暴露这一类入口 |
| `8000` | FastAPI `8000` | 本地 Swagger 和直接调试 | 公网部署时应收回到内部网络 |
| `55432` | PostgreSQL `5432` | 本地数据库调试 | 公网部署时不应映射到宿主机 |

后两个端口仍映射在本地 Compose 中，是当前学习环境的已知限制。

## 三、主要数据流

### 扫描一条 URL

```text
浏览器前端基础检查
-> POST /api/scan，JSON 请求经过宿主机 8080
-> Nginx 将 /api/scan 反向代理到 http://api:8000
-> FastAPI 使用 Pydantic 校验请求结构
-> 业务校验与 URL 规范化
-> 提取 30 个 URL-only 特征
-> FastAPI 调用已加载的 RandomForest
-> 按 0.1 阈值生成 label_result
-> API 通过 SQLAlchemy 将记录写入 PostgreSQL
-> API 返回 JSON
-> Nginx 返回响应
-> 浏览器展示风险结果和关键特征
```

数据库不可用或写入失败时，API 返回 `503`，不返回虚假的成功结果。模型预测在写入数据库前完成，因此数据库故障不会把未保存的扫描记录伪装成已保存记录。

### 查询扫描历史

```text
浏览器
-> GET /api/scans?limit=...&offset=...
-> Nginx
-> FastAPI
-> PostgreSQL 按 created_at DESC, scan_id DESC 查询
-> JSON 列表返回浏览器
```

### 信任边界

- 浏览器输入属于不可信数据，可能被直接脚本绕过，不依赖 React 校验保护后端。
- Nginx 是统一入口，但不是输入合法性证明；安全校验由 FastAPI、Pydantic 和业务逻辑完成。
- API 是数据库访问边界。浏览器不持有数据库凭据，也不直接连接 PostgreSQL。
- RandomForest 在 API 进程内运行，不是独立网络服务。
- CORS 是浏览器侧响应读取策略，不是认证机制，也不能阻止脚本直接发送 HTTP 请求。

## 四、威胁模型

| 资产 | 入口 | 威胁 | 影响 | 当前控制 | 尚存限制与改进方向 |
| --- | --- | --- | --- | --- | --- |
| 数据库凭据和扫描数据 | `postgres:5432` | 直接连接数据库，绕过 API 对数据读写 | 数据泄露、篡改、删除、服务不可用 | 数据库在 Compose 内部使用服务名访问 | 容器 `5432` 当前仍映射到宿主机 `55432`；公网部署前应移除映射并限制网络访问 |
| API 服务与历史数据 | `api:8000` | 绕过 Nginx 直接调用接口、批量扫描或查询历史 | 可用性受损、数据泄露、资源滥用 | 后端有请求体、URL 长度、CORS 和限流检查 | `8000` 当前仍映射到宿主机，且历史接口尚无用户认证；应取消公网映射并补充访问控制 |
| 模型判断的可信性 | `POST /api/scan` 的 URL 输入 | 构造特殊 URL，使特征接近正常样本，导致漏报（模型逃逸） | 恶意 URL 被判为 `normal`，判断完整性受损 | 30 个特征、阈值评估、格式校验和 Day 24 对抗样本测试 | 训练集采集偏差明显，真实世界样本不足，对抗集只有 30 条；需要更多独立样本和持续复评 |
| 原始 URL 的机密性 | URL 输入、日志和扫描历史 | URL 中可能包含 Token 或敏感查询参数，被未授权查看或长期保留 | 隐私泄露、凭据被继续使用 | 结构化日志不记录 URL、Authorization 和 Cookie | 数据库会保存原始 URL；缺少用户认证和数据保留期限；应最小化采集并设计访问控制与清理策略 |
| 服务可用性 | `/api/scan` 与 Nginx 入口 | 发送超大请求体或大量扫描请求 | 正常用户无法获得服务 | URL 最长 2048 字符、`Content-Length` 上限 16 KiB、每 IP 60 秒最多 5 次 | 限流记录只存在单进程内存；请求体限制依赖 `Content-Length`；应在 Nginx/ASGI 层限制实际读取字节并采用共享限流 |
| 模型文件完整性 | 容器文件系统 | 若容器或宿主机被攻破，模型文件可能被替换 | 系统性预测错误 | 模型打进 API 镜像、启动时加载，没有模型上传接口 | 端口暴露和容器权限问题可能扩大攻击面；需要最小权限、镜像安全和非 root 运行 |

## 五、已知限制

### 部署与网络

- 当前是本地 Docker Compose 一键部署，不是公网生产部署。
- API `8000` 和 PostgreSQL 容器端口 `5432` 仍通过宿主机 `55432` 暴露，扩大了攻击面。
- 尚未配置域名、TLS、防火墙、公网备份恢复和数据库迁移。
- Nginx 尚未配置生产级请求体上限、超时、缓存、安全头和访问日志策略。
- 前端容器没有独立健康检查。
- 早期创建的命名卷与当前 Compose 配置存在兼容警告，本次为保留数据未迁移。

### 模型与数据

- 正常样本普遍使用 HTTPS 和 `www.`，HTTP 样本均标为钓鱼，数据存在明显采集偏差。
- 固定测试集指标较高不代表真实世界效果，不能直接用于真实网站判定。
- 0.1 的部署阈值优先减少漏报，但会增加误报；`https://example.com/` 已被模型误报为钓鱼。
- Day 24 对抗集只有 30 条，覆盖范围和结论边界有限。
- 模型误报根因、概率校准和候选 `0.5` 阈值部署仍未解决。

### 安全与测试

- 限流计数保存在单个 Python 进程内，服务重启会清空，多进程不能共享。
- 请求体大小检查依赖 `Content-Length`，还不能阻止分块或流式超大请求。
- 日志不会记录原始 URL，但数据库会保存原始 URL，且目前没有用户认证、访问控制和保留期限。
- 审计日志尚未接入不可篡改存储、集中检索和轮转策略。
- 413、429 等中间件拒绝事件尚未写入完整审计日志。
- 自动化测试主要使用假 Session 或服务替身，真实 PostgreSQL 集成测试仍以手工验收为主。

## 六、复现步骤与验收清单

### 前置条件

- Docker Desktop 已启动。
- 当前终端能找到 `docker compose`。
- 在项目目录 `day1/` 中执行命令。

如果提示找不到 `docker`，先确认 Docker Desktop 已运行，再重新打开终端；仍不可用时，使用 Docker Desktop 安装目录中的 `docker.exe`。

### 本地三容器启动

1. 首次运行时，根据安全模板创建本地环境文件：

```powershell
Copy-Item .env.example .env
```

把 `.env` 中的占位密码替换为本地开发密码。不要覆盖已有 `.env`，不要把 `.env` 提交到 Git。

2. 构建并启动前端、API 和 PostgreSQL：

```powershell
docker compose up -d --build
```

3. 确认容器就绪：

```powershell
docker compose ps
```

预期结果：

- `postgres` 显示 `healthy`。
- `api` 显示 `healthy`。
- `frontend` 显示 `Up`，并映射 `8080->80/tcp`。

4. 通过 Nginx 检查反向代理：

```powershell
Invoke-RestMethod -Uri 'http://127.0.0.1:8080/api/ping' | ConvertTo-Json -Compress
```

预期结果：

```json
{"message":"pong"}
```

5. 打开浏览器访问 `http://127.0.0.1:8080/`，提交一条 URL，确认页面显示风险结果和关键特征。

6. 验证重启后数据仍在：

```powershell
docker compose down
docker compose up -d
```

重新打开页面，确认刚才的扫描记录仍能在历史列表中查到。

7. 结束本地服务：

```powershell
docker compose down
```

不要随意执行 `docker compose down -v`，它会删除数据库命名卷及其中数据。

### 10 分钟验收表

| 检查项 | 结果 |
| --- | --- |
| 能在 1 分钟内说清浏览器、Nginx、FastAPI、RandomForest、PostgreSQL 的关系 | 待首次阅读者实测 |
| 能找到 `.env.example` 与快速启动步骤，不误提交真实密码 | 待首次阅读者实测 |
| 执行 `docker compose ps` 能区分 `starting`、`healthy` 和失败 | 待首次阅读者实测 |
| 经 Nginx 的 `/api/ping` 返回 `pong` | Day 26 已验证 |
| 浏览器可以提交 URL 并看到真实模型结果 | Day 26 已验证 |
| 重启容器后历史记录仍在 | Day 26 已验证 |

“陌生人 10 分钟理解并启动”还需要用未参与开发的人实际计时验证，不能仅凭文档存在就判定通过。

## 七、简历项目描述

> 基于 Python、scikit-learn 和 RandomForest 构建恶意 URL 检测项目，从 URL 文本提取 30 个特征；固定测试集 F1 为 0.9939，但受训练集采集偏差影响，不将结果表述为真实世界准确率。

> 使用 FastAPI、PostgreSQL 和 React 实现 URL 扫描、持久化和历史展示闭环，通过 Docker Compose 完成本地三容器部署，并由 GitHub Actions 自动运行 54 项后端测试及前端 lint/build。

面试时需要能解释：

- 为什么测试集指标不能直接代表真实世界效果。
- 数据泄漏如何通过按域名分组切分避免。
- 为什么阈值调整会同时影响漏报和误报。
- 为什么浏览器不能直接访问数据库。
- Nginx、API、数据库和数据卷之间的边界。
- 当前部署仍是本地环境，哪些问题在公网部署前必须解决。
