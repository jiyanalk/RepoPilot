# RepoPilot

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![CLI](https://img.shields.io/badge/CLI-RepoPilot-green)
![Agent](https://img.shields.io/badge/Agent-OpenHands-orange)
![Evaluation](https://img.shields.io/badge/Eval-Supported-purple)
![License](https://img.shields.io/badge/License-Learning%20Project-lightgrey)

一个面向本地代码仓库维护任务的 AI Coding Agent，用来自动复现测试失败、定位代码问题、调用 Agent 修改代码、重新运行测试，并生成可审查的 Git Diff、修复报告、Trace 日志和评测结果。

RepoPilot 不是普通的代码问答机器人，而是一个围绕 **代码仓库维护流程** 设计的 Agent 应用层封装。

当前项目已实现：

- 基于 OpenHands SDK 的真实代码修复闭环
- CLI 任务入口
- MockBackend / OpenHandsBackend 抽象
- GLM / OpenAI-compatible API 配置
- 测试驱动修复流程
- Git Status / Git Diff / Changed Files 收集
- Markdown 修复报告
- JSONL Trace 日志
- 基础命令安全机制
- Eval Runner 批量评测
- 临时 workspace 隔离
- `eval_results.json` 与 `eval_report.md`

---

## 快速开始

安装依赖：

```bash
python -m pip install -r requirements.txt
```

复制环境变量文件：

```bash
cp .env.example .env
```

Windows PowerShell 可以使用：

```powershell
Copy-Item .env.example .env
```

配置 `.env`：

```env
LLM_PROVIDER=openai
LLM_MODEL=glm-4.5
LLM_API_KEY=your_api_key
LLM_BASE_URL=your_openai_compatible_base_url
OPENHANDS_WORKSPACE_TYPE=local
```

运行 mock backend：

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend mock \
  --trace \
  --verbose
```

运行 OpenHands backend：

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend openhands \
  --trace \
  --verbose
```

运行批量评测：

```bash
python -m repopilot.cli eval eval_tasks/ \
  --backend openhands \
  --trace \
  --verbose
```

---

## 终端输出示例

```text
Task: Fix the calculator bug and make all tests pass.
Repo path: ./examples/buggy_calculator
Backend: openhands

Initial test returncode: 1
Final test returncode: 0
Success: True

Changed files:
- examples/buggy_calculator/calculator.py

Report path: reports/repair_report_20260517_153000.md
Trace path: logs/session_20260517_153000.jsonl

Agent summary:
Root Cause: add() returned subtraction instead of addition.
Changed Files: calculator.py
Test Result: pytest -q passed.
Summary: Fixed the add function and verified all tests passed.
```

---

## 目录

- 项目特点
- 项目定位
- 当前具备能力
- Demo: buggy_calculator
- 修复报告输出内容
- Trace 日志说明
- 任务级评测
- 技术栈
- 项目结构
- 核心数据流
- 环境要求
- 安装
- 配置
- 运行方式
- 安全边界
- Current Status
- Roadmap
- 简历描述

---

## 项目特点

这个项目关注的不是单次代码问答，而是把代码仓库维护任务拆成一条完整链路：

```text
任务输入
  -> 运行初始测试
  -> 收集失败日志
  -> 构造 Agent Prompt
  -> 调用 OpenHands Agent
  -> 修改代码
  -> 再次运行测试
  -> 收集 Git Diff
  -> 生成修复报告
  -> 记录 Trace
  -> 批量评测
```

当前版本的特点主要有：

- **真实 Agent 修复闭环**：OpenHands backend 已能真实读取代码、编辑文件并重新运行测试。
- **测试驱动修复**：不是直接让模型生成代码，而是通过 `pytest` 反馈验证修改结果。
- **Backend 解耦设计**：通过 `AgentBackend` 抽象隔离 `MockBackend` 和 `OpenHandsBackend`。
- **结果可审查**：修复后自动收集 Git Status、Git Diff 和 Changed Files。
- **过程可追踪**：关键节点写入 JSONL Trace 日志，方便复盘 Agent 行为。
- **任务可评测**：支持批量 eval task，每个任务运行在独立临时 workspace 中。
- **基础安全防护**：对明显危险命令进行拦截或风险标记。
- **工程化实现**：相比单纯 Prompt demo，更强调完整流程、错误处理、日志和评测。

---

## 项目定位

RepoPilot 更偏向一个 **AI Coding Agent 应用层系统**，适合用于：

- 自动修复小型代码仓库中的测试失败
- 演示 Agent 如何在真实 repo 中读代码、改代码、跑测试
- 构建代码修复任务的评测流程
- 研究 OpenHands SDK 在本地代码维护任务中的应用
- 作为 AI 应用开发工程师 / LLM Agent 工程师简历项目

它不是生产级自动修复平台，而是一个面向学习、实验和作品集展示的轻量级系统。

---

## 当前具备能力

### 1. CLI 任务入口

已实现：

- `run`：运行单个代码仓库维护任务
- `eval`：批量运行评测任务
- 支持 `--backend mock`
- 支持 `--backend openhands`
- 支持 `--trace`
- 支持 `--verbose`

示例：

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend openhands \
  --trace \
  --verbose
```

### 2. Backend 抽象层

已实现：

- `AgentBackend` 抽象基类
- `MockAgentBackend`
- `OpenHandsAgentBackend`
- `get_backend(name)` 工厂函数

设计目标：

```text
RepoPilotAgent 不关心底层具体 Agent 实现。
它只依赖统一接口：backend.run(prompt, repo_path)
```

OpenHands SDK 的调用细节集中在：

```text
repopilot/backends/openhands_backend.py
```

### 3. OpenHands Agent 修复闭环

已实现：

- 读取 `.env` 中的模型配置
- 支持 OpenAI-compatible API，例如 GLM
- 创建 OpenHands LLM / Agent / Conversation
- 启用 TerminalTool、FileEditorTool、TaskTrackerTool
- 在 local workspace 中运行修复任务
- 通过 `ask_agent()` 生成执行总结

当前已验证 Demo：

```text
Initial test returncode: 1
Agent 修改 calculator.py
Final test returncode: 0
Success: True
```

### 4. 测试驱动修复流程

RepoPilot 会在 Agent 执行前后分别运行测试命令。

```text
initial_test = pytest -q
  ↓
构造 repair prompt
  ↓
OpenHands Agent 修复代码
  ↓
final_test = pytest -q
  ↓
根据 returncode 判断 success
```

`success` 判断规则：

```text
final_test["returncode"] == 0
```

### 5. Git 信息收集

已实现：

- `git status --short`
- `git diff`
- changed files 解析
- 非 Git 仓库时友好提示，不会崩溃

报告中会展示：

- Git Status
- Changed Files
- Git Diff

### 6. Markdown 修复报告

每次 `run` 任务都会生成：

```text
reports/repair_report_YYYYMMDD_HHMMSS.md
```

报告包含：

- 任务描述
- 目标仓库路径
- 初始测试结果
- Agent 执行总结
- 最终测试结果
- Git Status
- 修改文件
- Git Diff
- 结论

### 7. JSONL Trace 日志

开启 `--trace` 后，会生成：

```text
logs/session_YYYYMMDD_HHMMSS.jsonl
```

Trace 事件包括：

- `user_task`
- `initial_test`
- `agent_prompt`
- `agent_summary`
- `final_test`
- `git_status`
- `git_diff`
- `changed_files`
- `report_generated`
- `error`

敏感字段如 `api_key`、`token`、`secret`、`password`、`authorization` 会被脱敏。

### 8. 基础命令安全机制

已实现：

- `CommandGuard`
- 风险等级：`safe`、`warning`、`dangerous`
- 对明显危险命令进行阻断
- 对中风险命令进行标记

危险命令示例：

```text
rm -rf /
sudo
chmod -R 777
curl ... | bash
wget ... | sh
shutdown
reboot
```

警告命令示例：

```text
pip install
npm install
git reset
git checkout
docker
conda install
apt install
```

说明：当前安全机制主要保护 RepoPilot 自身的 `workspace.run_command()` 路径，不是生产级 sandbox。

### 9. Eval Runner 批量评测

已实现：

- 读取 `eval_tasks/*.json`
- 校验 task 字段
- 为每个任务复制独立临时 workspace
- 在临时 workspace 中初始化 Git
- 调用 `RepoPilotAgent`
- 输出 `eval_results.json`
- 输出 `eval_report.md`

每个评测任务会运行在：

```text
.repopilot_runs/{task_id}/workspace
```

这样不会污染原始 `examples/` 目录。

---

## Demo: buggy_calculator

示例仓库：

```text
examples/buggy_calculator/
├── calculator.py
├── test_calculator.py
└── README.md
```

初始 bug：

```python
def add(a, b):
    return a - b
```

测试期望：

```python
def test_add():
    assert add(2, 3) == 5
```

运行 RepoPilot：

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend openhands \
  --trace \
  --verbose
```

Agent 修复：

```diff
-    return a - b
+    return a + b
```

最终结果：

```text
2 passed
Success: True
```

---

## 修复报告输出内容

当前修复报告包含：

- 任务描述
- 目标仓库
- 初始测试结果
- Agent 执行总结
- 最终测试结果
- Git Status
- 修改文件
- Git Diff
- 结论

示例结构：

```markdown
# RepoPilot 修复报告

## 1. 任务描述

## 2. 目标仓库

## 3. 初始测试结果

## 4. Agent 执行总结

## 5. 最终测试结果

## 6. Git Status

## 7. 修改文件

## 8. Git Diff

## 9. 结论
```

---

## Trace 日志说明

Trace 使用 JSONL 格式，每一行是一条事件：

```json
{
  "timestamp": "2026-05-17T15:30:00",
  "event_type": "initial_test",
  "content": {
    "command": "pytest -q",
    "returncode": 1
  }
}
```

Trace 的作用：

- 复盘 Agent 执行过程
- 定位 backend 失败原因
- 分析 prompt 和测试结果
- 支撑后续可视化或实验分析

---

## 任务级评测

评测任务格式：

```json
{
  "id": "task_001_fix_bug",
  "source_repo": "examples/buggy_calculator",
  "instruction": "Fix the calculator bug and make all tests pass.",
  "test_command": "pytest -q",
  "task_type": "bug_fix"
}
```

运行评测：

```bash
python -m repopilot.cli eval eval_tasks/ \
  --backend openhands \
  --trace \
  --verbose
```

输出：

```text
eval_results.json
eval_report.md
```

`eval_results.json` 是机器可读结果。

`eval_report.md` 是人类可读报告，包含：

- Summary
- Task Results
- Failure Details
- Notes

---

## 技术栈

- Python 3.10+
- OpenHands Software Agent SDK
- OpenAI-compatible API / GLM
- pytest
- Git
- JSONL Trace
- Markdown Report
- argparse
- python-dotenv

---

## 项目结构

```text
RepoPilot/
├── repopilot/
│   ├── __init__.py
│   ├── cli.py
│   ├── agent.py
│   ├── prompts.py
│   ├── workspace.py
│   ├── report.py
│   ├── tracing.py
│   │
│   ├── backends/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── mock_backend.py
│   │   └── openhands_backend.py
│   │
│   ├── safety/
│   │   ├── __init__.py
│   │   └── command_guard.py
│   │
│   └── eval/
│       ├── __init__.py
│       ├── tasks.py
│       ├── runner.py
│       └── metrics.py
│
├── examples/
│   └── buggy_calculator/
│
├── eval_tasks/
│   └── task_001_fix_bug.json
│
├── reports/
├── logs/
├── docs/
├── tests/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .env.example
└── .gitignore
```

---

## 核心数据流

```text
用户输入任务
       │
       ▼
RepoPilot CLI
       │
       ▼
RepoPilotAgent
       ├─ validate workspace
       ├─ run initial_test
       ├─ build repair prompt
       ├─ call AgentBackend
       │    ├─ MockBackend
       │    └─ OpenHandsBackend
       │         └─ OpenHands SDK
       ├─ run final_test
       ├─ collect git status / diff
       ├─ write repair report
       └─ write trace log
       │
       ▼
CLI Summary / Report / Trace
```

评测数据流：

```text
eval_tasks/*.json
       │
       ▼
load_eval_tasks()
       │
       ▼
prepare_task_workspace()
       ├─ copy source_repo
       ├─ create .repopilot_runs/{task_id}/workspace
       └─ git init baseline
       │
       ▼
RepoPilotAgent.run()
       │
       ▼
eval_results.json
       │
       ▼
eval_report.md
```

---

## 环境要求

- Python >= 3.10
- Git
- pytest
- OpenHands Software Agent SDK
- OpenAI-compatible LLM API Key
- 推荐环境：Linux / macOS / WSL
- Windows 可运行基础功能，但 OpenHands / Shell / Git 行为可能需要额外配置
- Windows 本地运行 OpenHands backend 时建议使用 PowerShell 7+

---

## 安装

```bash
python -m pip install -r requirements.txt
```

如果使用虚拟环境：

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Windows PowerShell：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

---

## 配置

在项目根目录创建 `.env`：

```env
LLM_PROVIDER=openai
LLM_MODEL=glm-4.5
LLM_API_KEY=your_api_key
LLM_BASE_URL=your_openai_compatible_base_url
OPENHANDS_WORKSPACE_TYPE=local
```

配置说明：

- `LLM_PROVIDER`：当前建议使用 `openai`
- `LLM_MODEL`：模型名称，例如 `glm-4.5`
- `LLM_API_KEY`：模型 API Key
- `LLM_BASE_URL`：OpenAI-compatible API 地址
- `OPENHANDS_WORKSPACE_TYPE`：当前支持 `local`

---

## 运行方式

### 运行 mock backend

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend mock \
  --trace \
  --verbose
```

### 运行 OpenHands backend

```bash
python -m repopilot.cli run \
  --repo ./examples/buggy_calculator \
  --task "Fix the calculator bug and make all tests pass." \
  --test-command "pytest -q" \
  --backend openhands \
  --trace \
  --verbose
```

### 运行评测

```bash
python -m repopilot.cli eval eval_tasks/ \
  --backend openhands \
  --trace \
  --verbose
```

---

## 安全边界

RepoPilot 当前实现的是基础命令安全机制，而不是生产级安全沙箱。

已实现：

- 命令黑名单
- 风险等级判断
- dangerous 命令阻断
- warning 命令标记
- 命令结果记录安全字段

需要注意：

- 当前 CommandGuard 主要保护 RepoPilot 自己的 `workspace.run_command()`。
- OpenHands SDK 内部工具执行是否经过该 guard，取决于 SDK 工具接入方式。
- 生产环境建议结合 Docker sandbox、权限隔离、只读挂载和人工确认机制。
- 当前项目不应直接用于高权限生产环境。

---

## Current Status

已完成：

- CLI MVP
- RepoPilotAgent 主流程
- Backend 抽象层
- MockBackend
- OpenHandsBackend
- GLM / OpenAI-compatible API 配置
- 测试驱动修复
- Git Status / Diff 收集
- Markdown 修复报告
- JSONL Trace 日志
- CommandGuard 基础安全机制
- Eval Runner
- 临时 workspace 隔离
- `eval_results.json`
- `eval_report.md`

当前已验证：

- OpenHands backend 可以在 `buggy_calculator` 上完成真实修复闭环。
- Agent 能将 `return a - b` 修复为 `return a + b`。
- 最终 `pytest -q` 通过。

---

## Roadmap

后续计划：

- 支持 Docker workspace
- 支持更强的命令策略与人工确认机制
- 支持更多 benchmark tasks
- 支持多模型 backend 对比
- 支持 Rich 终端美化输出
- 支持 Web UI 展示 report / trace
- 支持 MCP tools
- 支持更复杂的真实开源仓库修复任务

---


## License

This project is intended for learning, research, and portfolio demonstration.
