# URL Risk Lab

一个用于学习 AI 恶意网址检测的零基础项目。`v0.1` 已完成 URL 规范化、30 个 URL 文本特征、RandomForest 离线训练、模型评估和命令行预测。FastAPI 扫描接口目前仍返回模拟结果，尚未接入真实模型。

项目只分析 URL 文本，不访问、点击或执行待检测网站。

## 当前功能

### FastAPI 接口

- `GET /health`：检查 API 服务是否正在运行。
- `GET /api/ping`：返回固定的 JSON 响应，用于验证接口连通性。
- `GET /docs`：打开 FastAPI 自动生成的 Swagger UI。
- `POST /api/scan`：接收 URL 文本，只允许 HTTP/HTTPS，并返回规范化结果。
- `GET /api/scans?limit=2`：返回模拟历史记录，`limit` 范围为 1 到 10。

注意：`POST /api/scan` 中的 `risk_score=0.2` 和 `label=safe` 仍是固定模拟值。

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
  "url": "HTTPS://Example.COM:443/login?next=/account#top"
}
```

`url` 是必填字符串。缺少该字段时，FastAPI 在进入业务函数前返回 `422`。

### 成功响应

状态码：`200`

```json
{
  "url_raw": "HTTPS://Example.COM:443/login?next=/account#top",
  "url_canonical": "https://example.com/login?next=/account",
  "domain": "example.com",
  "url_length": 39,
  "risk_score": 0.2,
  "label": "safe"
}
```

字段含义：

- `url_raw`：原样保留客户端提交的 URL。
- `url_canonical`：规范化后的 URL。
- `domain`：规范化后的主机名。
- `url_length`：规范化 URL 的字符数。
- `risk_score`：当前为模拟风险分数，范围为 0 到 1。
- `label`：根据模拟分数生成的展示标签。

### URL 规范化规则

- 协议和主机名转为小写。
- 删除 HTTP 默认端口 `80` 和 HTTPS 默认端口 `443`。
- 保留非默认端口，例如 `8443`。
- 空路径统一为 `/`。
- 保留路径和查询参数。
- 删除不会发送给服务器的片段，例如 `#top`。

### 错误码

- `400`：协议不是 HTTP/HTTPS、URL 缺少域名，或端口无法解析。
- `404`：请求的路径不存在。
- `422`：请求体缺少 `url`，或 `limit` 的类型、范围不合法。
- `500`：服务端发生未处理异常。客户端输入错误不应使用该状态码。

## 历史接口

```text
GET /api/scans?limit=1
```

- `limit` 是查询参数。
- 默认值为 `2`。
- 合法范围是 `1` 到 `10`。
- 返回数组，数组中的记录数量由 `limit` 决定。

```powershell
Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:8000/api/scans?limit=1'
```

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

Python 包版本记录在 `requirements.txt` 中：

```text
fastapi==0.115.12
uvicorn[standard]==0.34.2
pytest==9.2.0
httpx==0.28.1
pandas==3.1.0
tldextract==5.4.0
scikit-learn==1.7.2
```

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

## PowerShell 调用示例

扫描 URL：

```powershell
$body = '{"url":"HTTPS://Example.COM:443/login?next=/account#top"}'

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
15 passed, 1 warning
```

警告来自 `starlette.testclient` 对 `anyio.abc.BlockingPortal` 的第三方弃用提示，不影响测试结果。

当前测试覆盖：

- 缺少 `url` 返回 `422`
- 原样保留 `url_raw`
- 规范化 URL、域名的长度和模拟结果
- 保留非默认端口
- 非法协议和缺少域名返回 `400`
- 非法端口返回 `400`
- `limit` 限制返回数量
- 非法 `limit` 返回 `422`
- 共享 URL 规范化函数删除默认端口和片段
- 非法协议抛出可读 `ValueError`
- 特征提取固定返回 30 个数值特征
- IP 地址和编码协议特征
- 路径末尾 `/` 的边界处理
- CLI 成功输出概率和标签
- CLI 对非法 URL 返回非零退出码且不输出 Traceback

## 项目结构

```text
day1/
|-- app/
|   |-- __init__.py
|   |-- main.py
|   `-- url_utils.py
|-- models/
|   `-- day06/
|       `-- random_forest.joblib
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
|   `-- day07_predict.py
|-- test/
|   |-- test_day3.py
|   |-- test_day06_features.py
|   |-- test_day07_cli.py
|   `-- test_url_utils.py
|-- .gitignore
|-- README.md
`-- requirements.txt
```

`app/main.py` 是当前的服务入口。`app.main:app` 的含义是：在 `app` 包中找到 `main.py`，再使用其中名为 `app` 的 FastAPI 对象。

`app/url_utils.py` 是 API 和 CLI 共用的 URL 规范化入口。`scripts/day07_predict.py` 是离线命令行预测入口。

## 安全边界

- 当前只接收并规范化 URL 文本，不访问该网站。
- 不执行网页中的脚本，也不点击可疑链接。
- FastAPI `/api/scan` 的 `risk_score` 和 `label` 仍然是模拟结果。
- CLI 使用真实离线 RandomForest，不代表真实世界安全结论。
- 训练数据存在明显采集偏差：正常样本均使用 HTTPS 和 `www.`，HTTP 样本均标为钓鱼。
- 模型可能依赖 `has_https`、`starts_with_www` 等捷径特征，真实泛化能力尚未通过独立数据验证。
- 特征重要性表示模型总体使用程度，不是单条 URL 的因果解释。
- `joblib.load()` 只应加载自己生成或明确可信的模型文件。
- 当前尚未接入数据库、前端、Docker 或生产部署。
- `.venv` 是本地生成的虚拟环境，不提交到 Git。
- 依赖通过 `requirements.txt` 重建。
