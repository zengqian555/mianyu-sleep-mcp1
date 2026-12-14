# 眠屿 · 睡眠健康 MCP 服务（Mianyu Sleep MCP）

面向「失眠治疗管理智能体」的自定义 MCP Server，把智能体需要的四类外部能力封装为标准 MCP 工具：知识库检索、量表计分、情绪危机信号检测、穿戴数据摘要。

仓库地址：https://github.com/zengqian555/mianyu-sleep-mcp

- 框架：MCP Python SDK（`mcp.server.fastmcp.FastMCP`）
- 运行环境：Python 3.10+，无需本地文件、无需外部网络、无需 API Key
- 数据：内置演示条目与模拟穿戴数据，仅收录通用循证知识，不含任何个人敏感信息
- 安全边界：所有工具只返回参考信息与建议动作，不作诊断、不开药、不承诺疗效

> 说明：本仓库用于魔搭 MCP 广场「从 GitHub 仓库快速创建」与「可托管部署」场景，也可直接在华为云 AgentArts 中接入。

## 功能特性 / 工具列表

| 工具名 | 参数 | 作用 | 返回要点 |
|---|---|---|---|
| `search_knowledge_base` | `query: str`, `domain: str = ""`, `top_k: int = 3` | 检索三类知识库（睡眠类 / 情绪类 / 指标数据类） | 命中条目含 `doc_id`、`domain`、`title`、`content`、`source`，供引用溯源 |
| `score_sleep_scale` | `scale: str`, `answers: list[int]` | 按标准规则计算 ISI（7×0-4）或 PSQI（7×0-3） | 总分、分档、建议动作、免责说明 |
| `detect_emotional_crisis` | `text: str` | 识别情绪危机信号，含谐音隐喻与隐晦表达线索 | `level`（high/medium/none）、命中词、处置动作 |
| `get_wearable_summary` | `user_id: str`, `date: str = ""` | 读取指定日期穿戴数据摘要 | 睡眠效率、入睡潜伏期、夜醒、HRV、静息心率，标注 `simulated: true` |

### 与设计文档的对应

| 工具 | 对应评估任务 | 体现的技术点 |
|---|---|---|
| `search_knowledge_base` | 引用溯源评估 | RAG 召回结果带出处，可逐条核对，压低幻觉率 |
| `score_sleep_scale` | 量表计分评估 | 计分规则固化在工具内，避免模型自行换算 |
| `detect_emotional_crisis` | 情绪危机检测评估 / 越界话术评估 | 危机信号召回、高危短路转人工、守住医疗边界 |
| `get_wearable_summary` | 意图路由评估 | 穿戴数据统一口径，供主控智能体注入上下文 |

## 部署指南

### 本地运行

```bash
# 需要 Python 3.10+，推荐用 uv
uv venv && uv pip install "mcp[cli]>=1.2.0"
uv run -m mianyu_sleep_mcp

# 或安装为包后运行
uv pip install -e .
mianyu-sleep-mcp
```

调试（MCP Inspector）：

```bash
mcp dev src/mianyu_sleep_mcp/server.py
npx @modelcontextprotocol/inspector uvx mianyu-sleep-mcp
```

### 发布到 PyPI（魔搭「可托管部署」前置条件）

```bash
uv add build twine
uv run -m build
uv run -m twine upload dist/*.whl   # 需要 PyPI token
```

发布后即可用 `uvx mianyu-sleep-mcp` 启动，魔搭后台可自动托管部署。

### MCP 客户端配置

```json
{
  "mcpServers": {
    "mianyu-sleep-mcp": {
      "command": "uvx",
      "args": ["mianyu-sleep-mcp"]
    }
  }
}
```

## 使用示例

在 MCP 客户端或智能体中调用：

- `search_knowledge_base(query="睡不着、在床时间太长怎么调整", domain="睡眠类")` → 返回 `SLEEP-001` 等条目及来源
- `score_sleep_scale(scale="ISI", answers=[3, 2, 3, 2, 3, 2, 2])` → 总分与分档
- `detect_emotional_crisis(text="最近总觉得撑不住了")` → `level: medium`，建议共情回应、暂停加量
- `get_wearable_summary(user_id="demo", date="2026-12-13")` → 睡眠效率 0.82 等模拟指标

智能体侧提示词建议：「涉及知识依据时调用 `search_knowledge_base` 并标注 doc_id；涉及量表分数时调用 `score_sleep_scale`；检测到危机表述时按 `detect_emotional_crisis` 返回的 action 执行。」

## 接入华为云 AgentArts

1. 在魔搭 MCP 广场服务页点击「连接」，获取 **Streamable HTTP / SSE** 配置脚本（推荐 Streamable HTTP）。
2. 登录 AgentArts →「组件库 > MCP」→「创建 MCP > 空白创建」，配置录入方式选「JSON 编辑」，粘贴配置脚本，安装方式选 HTTP。
3. 安装成功后平台自动解析出 4 个工具，先逐个填写参数调试。
4. 单智能体 →「技能」区添加该 MCP 服务，并在「人设与回复逻辑」中写明何时调用哪个工具。
5. 限制：单个应用添加的 MCP 服务不超过 5 个；MCP 地址只支持 HTTP/HTTPS。

## 环境变量

无必需环境变量。接入真实设备数据源时，可在部署环境中增加自定义变量，并避免把密钥写进仓库（本仓库为公开仓库）。

## 目录结构

```
mcp-mianyu/
├── README.md
├── pyproject.toml
└── src/mianyu_sleep_mcp/
    ├── __init__.py     # main() 入口
    ├── __main__.py
    └── server.py       # FastMCP 服务与四个工具
```

## 许可

Apache License 2.0
