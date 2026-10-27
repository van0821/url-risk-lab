# URL Risk Lab

一个用于学习 FastAPI 和 HTTP 接口的零基础练习项目。当前只完成了第一天的服务骨架，不访问或分析任何真实网站。

## 当前功能

- `GET /health`：检查 API 服务是否正在运行。
- `GET /api/ping`：返回一个固定的 JSON 响应，用于验证接口是否连通。
- `GET /docs`：打开 FastAPI 自动生成的 Swagger UI。

## 环境要求

- Python 3.13.1
- Git
- PowerShell

Python 包的版本记录在 `requirements.txt` 中：

```text
fastapi==0.115.12
uvicorn[standard]==0.34.2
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

## 项目结构

```text
day1/
|-- app/
|   `-- main.py
|   `-- __init__.py
|-- .gitignore
|-- README.md
`-- requirements.txt
```

`app/main.py` 是当前的服务入口。`app.main:app` 的含义是：在 `app` 包中找到 `main.py`，再使用其中名为 `app` 的 FastAPI 对象。

## 安全边界

- 当前接口不会访问任何外部网站。
- 项目最终只分析 URL 文本，不执行网页中的脚本。
- 不要为了测试而直接点击可疑链接。
- `.venv` 是本地生成的虚拟环境，不提交到 Git；依赖通过 `requirements.txt` 重建。
