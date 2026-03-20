---
name: tbcheck
description: |
  SIPF 系统投保报送情况自动化检查工具。用于运行和管理投保报送情况的检查任务，查看运行日志，排查执行时的问题。

  该工具具备基于北京时间的自动核查逻辑：
  - 晚间执行：确认当日除 A13、A14 外的文件报送成功。
  - 上午执行：确认前一工作日除 A14 外的文件报送成功。

  触发条件：当用户提及以下关键字时自动触发：
  - 投保报送、报送情况、数据处理情况
  - 数据报送检查
  - tbcheck

  适用场景：
  - 执行 SIPF 系统投保报送情况检查
  - 查看检查执行结果和运行日志
  - 排查检查运行时的错误
  - 配置检查环境变量
---

# SIPF 系统投保报送情况检查 Skill

自动化执行 SIPF 系统投保数据报送及处理情况的检查任务，帮助业务人员快速了解数据报送状态。

## 目录结构

```text
scripts/
├── src/
│   ├── __init__.py      # 包标识
│   ├── main.py          # 入口文件
│   ├── config.py        # 配置管理
│   ├── logger.py        # 日志模块
│   ├── browser_manager.py # 浏览器管理
│   ├── auth.py          # 登录认证（含验证码 OCR）
│   ├── scraper.py       # 数据抓取
│   └── alerter.py       # 告警模块
├── requirements.txt     # Python 依赖
└── .env.template        # 环境变量模板
```

## 环境安装

### 1. 获取代码 (适用于 OpenClaw 等框架)

通过 Git 克隆仓库获取最新的检查工具代码：

```bash
git clone [https://github.com/rfiacne/tbcheck.git](https://github.com/rfiacne/tbcheck.git)
cd tbcheck/scripts
```

### 2. 系统要求

- Windows Server / Windows 10+
- Python 3.9+

### 3. 创建虚拟环境（推荐）

```bash
python -m venv venv
venv\Scripts\activate
```

### 4. 安装依赖

```bash
pip install -r requirements.txt
```

### 5. 安装 Playwright 浏览器

```bash
playwright install chromium
```

### 6. 配置环境变量

```bash
copy .env.template .env
```

编辑 `.env` 文件，设置业务登录凭证：

```env
SIPF_USERNAME=your_username
SIPF_PASSWORD=your_password
```

## 快速使用

### 执行检查

```bash
# 确保在 scripts 目录下
python -m src.main
```

### 调试模式

修改 `.env` 中的 `HEADLESS="false"` 可显示浏览器界面，便于观察系统页面的实际操作过程。

## 核心功能

### 1. 执行报送情况检查

检查流程：
1. 自动登录 SIPF 系统
2. 导航到【更多】→【数据报送】→【数据处理情况】页面
3. 提取表格中的文件处理状态
4. 验证所有投保报送文件是否“处理成功”
5. 输出报送情况的检查结果

### 2. 查看检查结果

检查完成后会输出：
- **成功**：全部文件处理成功
- **异常**：列出处理异常的报送文件及其当前状态

### 3. 排查问题

#### 查看日志

日志按天切割保存在 `logs/` 目录（运行时自动创建）。

#### 查看错误快照

运行异常时自动保存到 `logs/snapshots/`：
- `crash_YYYYMMDD-HHMMSS.png` - 屏幕截图
- `crash_YYYYMMDD-HHMMSS.html` - 页面源码

#### 验证码调试

验证码图片保存在 `logs/snapshots/captcha/`，格式：`captcha_YYYYMMDD-HHMMSS_attempt0_xxxx.png`

## 环境配置

### 完整配置项

```env
# ====== 鉴权与目标系统配置 ======
SIPF_LOGIN_URL="[http://www.sipf.com.cn/jhpt/home/](http://www.sipf.com.cn/jhpt/home/)"
SIPF_DATA_STATUS_URL="[http://www.sipf.com.cn/jhpt/home/](http://www.sipf.com.cn/jhpt/home/)"

# SIPF 系统登录账号
SIPF_USERNAME="YOUR_ADMIN_USERNAME"
SIPF_PASSWORD="YOUR_ADMIN_PASSWORD"

# ====== 告警通道配置 ======
# 支持 wechat (企业微信), dingtalk (钉钉), feishu (飞书)
WEBHOOK_TYPE="wechat"
WEBHOOK_URL="[https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxx](https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxx)"

# ====== 浏览器与执行配置 ======
HEADLESS="true"
RETRY_COUNT="3"
TIMEOUT_MS="30000"
```

## 定时任务配置

### Windows 任务计划程序

1. 打开**任务计划程序**
2. 创建基本任务，名称：`SIPF 投保报送情况自动检查`
3. 触发器：每天，设定业务需要的执行时间
4. 操作：启动程序
   - 程序：`scripts\venv\Scripts\python.exe`
   - 参数：`-m src.main`
   - 起始于：`scripts`（请填写绝对路径）

## 常见问题排查

### 1. 登录失败

检查 `.env` 中的用户名密码配置是否正确。

### 2. 验证码识别错误

查看 `logs/snapshots/captcha/` 下的验证码图片，确认 OCR 识别结果。

### 3. 找不到页面元素

查看 `logs/snapshots/` 下的快照截图，确认 SIPF 系统的页面结构是否有升级或变化。

### 4. 网络或系统超时

调整 `.env` 中的 `TIMEOUT_MS` 参数（默认 30000ms）。

### 5. 浏览器启动失败

确保已安装 Playwright 浏览器：
```bash
playwright install chromium
```

## 迁移指南

将此 skill 迁移到新环境时：

1. 通过 Git 重新 clone 代码或复制整个 `tbcheck/` 目录
2. 按“环境安装”步骤重新配置运行环境
3. 创建 `.env` 文件并填入真实的业务配置账号

## 操作指南

当用户请求执行投保报送检查时：

1. 确认环境配置正确（`.env` 文件）
2. 运行检查命令：`cd scripts && python -m src.main`
3. 查看并反馈报送数据的处理状态
4. 如遇执行异常，查看日志和快照文件辅助定位

当用户请求排查报错时：

1. 查看 `logs/` 目录下的最新运行日志
2. 查看 `logs/snapshots/` 下的错误快照，确认是否为 SIPF 系统自身的业务报错
3. 根据错误信息定位并反馈具体原因
