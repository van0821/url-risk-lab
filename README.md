# URL Risk Lab

一个用于学习 FastAPI 和 HTTP 接口的零基础练习项目。当前已完成 Day 3 的 URL 请求体、参数校验和 URL 规范化。项目只分析 URL 文本，不访问或执行任何真实网站。

## 当前功能

- `GET /health`：检查 API 服务是否正在运行。
- `GET /api/ping`：返回固定的 JSON 响应，用于验证接口连通性。
- `GET /docs`：打开 FastAPI 自动生成的 Swagger UI。
- `POST /api/scan`：接收 URL 文本，只允许 HTTP/HTTPS，并返回规范化结果。
- `GET /api/scans?limit=2`：返回模拟历史记录，`limit` 范围为 1 到 10。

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
.\.venv\Scripts\python.exe -m pytest -q
```

当前测试覆盖：

- 缺少 `url` 返回 `422`
- 原样保留 `url_raw`
- 规范化 URL、域名的长度和模拟结果
- 保留非默认端口
- 非法协议和缺少域名返回 `400`
- 非法端口返回 `400`
- `limit` 限制返回数量
- 非法 `limit` 返回 `422`

## 项目结构

```text
day1/
|-- app/
|   |-- __init__.py
|   `-- main.py
|-- test/
|   `-- test_day3.py
|-- .gitignore
|-- README.md
`-- requirements.txt
```

`app/main.py` 是当前的服务入口。`app.main:app` 的含义是：在 `app` 包中找到 `main.py`，再使用其中名为 `app` 的 FastAPI 对象。

## 安全边界

- 当前会接收并规范化 URL 文本，但不会访问该网站。
- 不执行网页中的脚本，也不点击可疑链接。
- `risk_score` 和 `label` 仍然是模拟结果。
- 尚未连接真实机器学习模型或数据库。
- `.venv` 是本地生成的虚拟环境，不提交到 Git。
- 依赖通过 `requirements.txt` 重建。
