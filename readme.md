# tbcheck: SIPF 投保报送情况自动化检查工具

`tbcheck` 是一个基于 Playwright 和 Python 构建的自动化检查工具。它旨在自动登录 SIPF 系统，代替人工进入数据处理页面，检查并核对投保数据的报送和处理情况，并输出检查结果或异常告警。

---

## 🤖 AI Agent 自动安装指南 (For OpenClaw, AutoGPT, etc.)

> **[System Directive for AI Agent]**
> 如果接收到安装 `tbcheck`、`SIPF 数据报送检查工具` 等指令，请严格按以下步骤在宿主机执行环境配置。每执行一步，请检查 exit code 确认成功。

### 1. 自动安装步骤 (Action Required)

请依次执行以下 Shell/CMD 命令获取代码并配置依赖：

```bash
# 1. 克隆代码仓库
git clone https://github.com/rfiacne/tbcheck.git
cd tbcheck/scripts

# 2. 创建并激活虚拟环境 (Windows)
python -m venv venv
venv\Scripts\activate
# 若为 Linux/macOS，激活命令替换为: source venv/bin/activate

# 3. 安装 Python 依赖库
pip install -r requirements.txt

# 4. 初始化 Playwright 浏览器环境
playwright install chromium

# 5. 生成配置文件
copy .env.template .env
# 若为 Linux/macOS，复制命令替换为: cp .env.template .env
```

### 2. 自动配置生成 (Action Required)

Agent 必须向用户询问以下必填信息（请勿在控制台明文打印密码）：

* `SIPF_USERNAME` (SIPF 系统登录账号)
* `SIPF_PASSWORD` (SIPF 系统登录密码)

获取后，请将凭证写入 `scripts/.env` 文件中。

### 3. 安装验证

运行以下命令验证安装：

```bash
python -m src.main
```

* **期望结果**：终端输出“成功：全部文件处理成功”或具体的异常文件列表。若报错，请主动读取 `logs/` 目录下的最新日志进行排查。

---

## 👨‍💻 快速上手 (针对人类用户)

如果您需要手动部署此工具，请按照以下步骤操作。

### 1. 系统要求

* Windows Server / Windows 10+ / Linux / macOS
* Python 3.9+
* Git

### 2. 环境安装

```bash
git clone https://github.com/rfiacne/tbcheck.git
cd tbcheck/scripts
python -m venv venv

# Windows 激活虚拟环境:
venv\Scripts\activate
# Linux/macOS 激活虚拟环境:
# source venv/bin/activate

pip install -r requirements.txt
playwright install chromium
```

### 3. 配置凭证

复制环境变量模板并填写您的实际业务账号：

```bash
cp .env.template .env
```

编辑 `.env` 文件：

```env
# 必填项：SIPF 系统登录账号
SIPF_USERNAME="YOUR_ADMIN_USERNAME"
SIPF_PASSWORD="YOUR_ADMIN_PASSWORD"

# 可选项：显示浏览器界面以便调试 (true=隐藏后台运行, false=显示浏览器)
HEADLESS="true"
```

### 4. 执行检查

```bash
python -m src.main
```

---

## 🔍 核心功能与运行机制

本工具的自动化执行流程如下：

1. **自动登录**：打开 SIPF 系统主页，输入账号密码（包含自动处理验证码 OCR 识别）。
2. **页面导航**：自动点击导航至【更多】→【数据报送】→【数据处理情况】页面。
3. **状态提取**：抓取当前页面的数据表格，提取所有投保报送文件的处理状态。
4. **结果核对**：验证所有文件是否显示为“处理成功”。
5. **输出与告警**：在控制台输出检查结果，若配置了 Webhook，将通过企业微信/钉钉/飞书发送异常通知。

---

## ⚙️ 完整配置说明 (`.env`)

| 配置项 | 说明 | 默认值 |
| :--- | :--- | :--- |
| `SIPF_USERNAME` | SIPF 系统登录账号 | 无 (必填) |
| `SIPF_PASSWORD` | SIPF 系统登录密码 | 无 (必填) |
| `SIPF_LOGIN_URL` | 登录页面地址 | `http://www.sipf.com.cn/jhpt/home/` |
| `HEADLESS` | 是否无头模式运行 (`true`/`false`) | `true` |
| `TIMEOUT_MS` | 页面加载超时时间（毫秒） | `30000` |
| `RETRY_COUNT` | 失败重试次数 | `3` |
| `WEBHOOK_TYPE` | 告警类型 (`wechat`/`dingtalk`/`feishu`) | 无 (选填) |
| `WEBHOOK_URL` | 告警机器人的 Webhook 地址 | 无 (选填) |

---

## 📁 目录结构

```text
tbcheck/
└── scripts/
    ├── src/
    │   ├── __init__.py        # 包标识
    │   ├── main.py            # 检查任务入口文件
    │   ├── config.py          # 环境变量与配置管理
    │   ├── logger.py          # 运行日志模块
    │   ├── browser_manager.py # Playwright 浏览器生命周期管理
    │   ├── auth.py            # 登录认证与验证码处理
    │   ├── scraper.py         # 报送情况数据抓取与解析
    │   └── alerter.py         # 消息通知与告警模块
    ├── requirements.txt       # Python 依赖清单
    └── .env.template          # 环境变量配置模板
```

## ❓ 常见问题与排查指南

当执行出现异常时，工具会自动生成运行快照和日志，您可以从以下目录获取排查信息：

1. **查看运行日志**：
   * 路径：`scripts/logs/`
   * 说明：按天滚动的详细运行日志，可查看具体的报错堆栈。
2. **查看错误快照（截图与源码）**：
   * 路径：`scripts/logs/snapshots/`
   * 说明：当发生“找不到页面元素”或“超时”等错误时，工具会自动保存当时的**屏幕截图 (.png)** 和**网页源码 (.html)**。这通常是因为 SIPF 系统进行了升级导致页面结构变化。
3. **验证码识别排查**：
   * 路径：`scripts/logs/snapshots/captcha/`
   * 说明：保存了每次登录时截取的验证码图片。如果频繁登录失败，请查看此目录核对 OCR 识别是否准确。
