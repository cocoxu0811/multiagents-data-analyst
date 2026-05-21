# DataAnalyst AI — Multi-Agent 自动化数据分析系统

企业级多 Agent 数据分析平台，基于 **LangGraph** 编排 5 个专职 AI Agent，实现从数据上传到可视化报告的全自动分析流水线。

## 架构概览

```
用户上传数据 → SchemaAgent(数据理解) → SQLAgent(查询生成)
    → AnalysisAgent(统计分析) → VizAgent(可视化) → ReportAgent(报告生成)
```

### 核心 Agent

| Agent | 职责 | 工具 |
|-------|------|------|
| **SchemaAgent** | 自动理解数据结构、类型、语义 | `inspect_schema`, `get_column_stats` |
| **SQLAgent** | Text-to-SQL 查询生成与执行 | `execute_sql` |
| **AnalysisAgent** | 描述性统计、趋势、相关性、异常检测 | `descriptive_stats`, `trend_analysis`, `correlation`, `anomaly_detection` |
| **VizAgent** | 智能推荐图表类型并生成 ECharts spec | `recommend_chart`, `generate_echart_option` |
| **ReportAgent** | 汇总所有发现，生成 Markdown 报告 | LLM 直接生成 |

### 技术亮点

- **LangGraph StateGraph**: 有向图编排 + 条件边 + SQL 重试循环
- **Human-in-the-loop**: SQL 审批机制（生成 → 预览 → 确认 → 执行）
- **流式架构**: WebSocket 实时推送每个 Agent 的执行状态
- **错误恢复**: SQL 执行失败自动重试（带错误反馈），最多 3 次
- **数据安全**: 只允许 SELECT 查询，禁止 DDL/DML 操作

## 技术栈

**后端**: Python · FastAPI · LangGraph · DuckDB · pandas  
**前端**: Next.js 16 · React · Tailwind CSS · ECharts  
**LLM**: Minimax2.7 (OpenAI 兼容 API)  
**部署**: Docker Compose

## 快速开始

### 环境要求

- Python 3.12+
- Node.js 22+
- Minimax API Key

### 1. 后端

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入 MINIMAX_API_KEY

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### 2. 前端

```bash
cd frontend
npm install
npm run dev
```

打开 http://localhost:3000 即可使用。

### 3. Docker 一键启动

```bash
# 先配置 backend/.env
docker compose up --build
```

### 运行测试

```bash
cd backend
pytest tests/ -v
```

## 项目结构

```
multiagents/
├── backend/
│   ├── app/
│   │   ├── main.py                # FastAPI 入口
│   │   ├── config.py              # 配置管理
│   │   ├── api/
│   │   │   ├── routes.py          # REST + WebSocket 端点
│   │   │   └── schemas.py         # Pydantic 模型
│   │   ├── agents/
│   │   │   ├── state.py           # LangGraph State 定义
│   │   │   ├── graph.py           # 主编排图（核心）
│   │   │   ├── llm.py             # LLM 工厂
│   │   │   ├── schema_agent.py    # 数据理解 Agent
│   │   │   ├── sql_agent.py       # SQL 生成执行 Agent
│   │   │   ├── analysis_agent.py  # 统计分析 Agent
│   │   │   ├── viz_agent.py       # 可视化 Agent
│   │   │   └── report_agent.py    # 报告生成 Agent
│   │   ├── tools/
│   │   │   ├── db_tools.py        # DuckDB 工具
│   │   │   ├── analysis_tools.py  # pandas 统计工具
│   │   │   └── viz_tools.py       # ECharts spec 生成
│   │   └── services/
│   │       ├── file_service.py    # 文件上传
│   │       └── session_service.py # 会话管理
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/page.tsx           # 主页面
│   │   ├── components/            # UI 组件
│   │   └── lib/                   # 工具函数 + WebSocket
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── README.md
```

## API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/upload` | 上传数据文件，返回 session_id 和 schema 预览 |
| GET | `/api/sessions` | 列出所有分析会话 |
| GET | `/api/sessions/{id}` | 获取会话详情和历史 |
| POST | `/api/analyze` | 同步分析（测试用） |
| WS | `/api/ws/analyze/{id}` | WebSocket 流式分析 |

## License

MIT
