# AGENTS.md — GarmentKeeper 项目记忆

> 衣橱管理系统：个人服饰可视化管理 + AI 智能穿搭推荐 + 衣橱宠物 NPC 伴侣

## 项目概览

GarmentKeeper 是一款全栈衣橱管理应用，核心功能包括服饰 CRUD 管理、AI 智能分析（图片识别）、天气驱动穿搭推荐、基于 LLM 的智能穿搭顾问 Agent，以及具有性格/情感/记忆的衣橱宠物 NPC 伴侣系统。

- **语言**: Python (后端) + JavaScript (前端)
- **主框架**: Flask + Vue.js 3
- **数据库**: MySQL 8.0 (SQLAlchemy ORM)
- **部署**: Docker Compose (Nginx + Flask/Gunicorn + MySQL)
- **AI 集成**: 阿里云通义千问 (qwen-vl-plus) / OpenAI 兼容 API
- **天气服务**: 和风天气 / OpenWeatherMap

---

## 技术栈详情

### 后端 (`backend/`)

| 组件 | 版本/说明 |
|---|---|
| Python | 3.9+ (Docker 用 3.11-slim) |
| Flask | 3.0.0 |
| Flask-SQLAlchemy | 3.1.1 |
| Flask-JWT-Extended | 4.6.0 (token 有效期 7 天) |
| Flask-CORS | 4.0.0 |
| Flask-Migrate | Alembic 数据库迁移 |
| PyMySQL | 1.1.0 |
| Pillow | 10.1.0 (图片处理) |
| requests | 2.31.0 (天气/AI API 调用) |
| openai | LLM 服务集成 (llm_service.py) |
| Gunicorn | 21.2.0 (生产 WSGI) |

### 前端 (`frontend/`)

| 组件 | 版本/说明 |
|---|---|
| Vue.js | 3.3.11 |
| Vue Router | 4.2.5 (history mode) |
| Pinia | 2.1.7 (状态管理) |
| Axios | 1.6.2 (HTTP 客户端) |
| Vite | 5.0.8 (构建工具) |

### 基础设施

| 组件 | 说明 |
|---|---|
| Docker Compose | 三容器架构: mysql + backend + frontend |
| Nginx | 前端静态文件 + API 反向代理 |
| MySQL | 8.0, utf8mb4 编码 |

---

## 架构

```
Client → Nginx (:80/:443)
            ├── Static Files (Vue SPA)
            └── /api/* → Flask (:5000) → MySQL (:3306)
                            ├── AI API (通义千问/OpenAI)
                            └── Weather API (和风天气)
```

### 后端架构 (Flask 应用工厂模式)

```
backend/
├── run.py                    # 入口: create_app() + app.run()
├── config.py                 # Config 类 (dev/prod), 环境变量驱动
├── app/
│   ├── __init__.py           # create_app(), CORS, JWT, db.init, register_routes
│   ├── models/               # SQLAlchemy 模型
│   │   ├── __init__.py       # db = SQLAlchemy(), 导出所有模型
│   │   ├── user.py           # User (users 表): 认证, password_hash, is_admin
│   │   ├── garment.py        # Garment (garments 表): 服饰信息 + 图片路径
│   │   ├── conversation.py   # Conversation + Message: Agent 对话系统
│   │   ├── preference.py     # UserPreference: 用户风格偏好 (5 类 + 3 来源)
│   │   └── recommendation.py # Recommendation: 推荐记录 + 反馈
│   ├── routes/               # Blueprint API 路由
│   │   ├── __init__.py       # register_routes() 注册所有蓝图
│   │   ├── auth.py           # /api/auth/* — 登录、个人信息、密码修改
│   │   ├── admin.py          # /api/admin/* — 用户管理 (admin_required 装饰器)
│   │   ├── garment.py        # /api/garments/* — 服饰 CRUD, 图片上传, AI 分析
│   │   ├── recommend.py      # /api/recommend/* — 天气查询, 穿搭推荐 (AI/规则)
│   │   └── agent.py          # /api/agent/* — 智能穿搭顾问 Agent
│   ├── services/             # 业务逻辑层
│   │   ├── agent_service.py  # AgentService: 对话处理 + LLM 调用 + 推荐生成
│   │   ├── llm_service.py    # LLMService: OpenAI 兼容 API, 重试, 响应解析
│   │   ├── prompts.py        # Agent 系统提示词 + 上下文构建
│   │   ├── preference_service.py  # 偏好提取/学习/管理
│   │   └── fallback_service.py    # 规则兜底推荐 (LLM 不可用时)
│   └── utils/                # 工具函数
│       ├── file_handler.py   # 图片上传/删除
│       ├── ai_analyzer.py    # AI 视觉分析 (通义千问 VL)
│       ├── weather.py        # 天气 API 封装
│       └── outfit_recommender.py  # 穿搭推荐逻辑 (AI + 规则)
├── migrations/               # Alembic 数据库迁移
├── uploads/                  # 用户上传图片存储
└── Dockerfile                # python:3.11-slim + gunicorn
```

### 前端架构 (Vue 3 SPA)

```
frontend/
├── index.html
├── vite.config.js            # 端口 3000, /api 代理到 :5000, @ → src/
├── src/
│   ├── main.js               # App 入口
│   ├── App.vue               # 根组件
│   ├── api/
│   │   ├── index.js          # Axios 实例 (JWT 拦截器, 401 自动跳转登录)
│   │   └── agent.js          # Agent API 封装 (65s 超时)
│   ├── router/
│   │   └── index.js          # 路由: Login, Home, Recommend, Profile, Admin
│   ├── store/                # Pinia 状态管理
│   │   ├── user.js           # 用户认证状态
│   │   ├── garment.js        # 服饰数据
│   │   ├── agent.js          # Agent 对话状态
│   │   ├── outfit.js         # 穿搭推荐状态
│   │   ├── outfitLog.js      # 推荐历史
│   │   └── recommend.js      # 推荐功能状态
│   ├── views/                # 页面组件
│   │   ├── Login.vue         # 登录页
│   │   ├── Home.vue          # 首页 (衣橱管理)
│   │   ├── Recommend.vue     # 穿搭推荐 (含 Agent 对话)
│   │   ├── Profile.vue       # 个人中心
│   │   └── Admin.vue         # 管理后台
│   ├── components/           # 通用组件
│   │   ├── ChatMessages.vue  # Agent 聊天消息列表
│   │   ├── ConversationDrawer.vue  # 会话历史抽屉
│   │   └── QuickActions.vue  # 快捷操作按钮
│   └── assets/               # 静态资源
├── nginx.conf                # 生产 Nginx 配置
└── Dockerfile                # node:18-alpine (构建) → nginx:alpine (运行)
```

---

## API 路由总览

| 前缀 | 蓝图 | 认证 | 功能 |
|---|---|---|---|
| `/api/auth` | auth_bp | 部分 | 登录、个人信息、密码、健康检查 |
| `/api/admin` | admin_bp | admin_required | 用户 CRUD、密码重置 |
| `/api/garments` | garment_bp | JWT | 服饰 CRUD、图片上传/获取、AI 分析、统计 |
| `/api/recommend` | recommend_bp | JWT | 天气查询、AI/规则穿搭推荐 |
| `/api/agent` | agent_bp | JWT | 对话管理、消息聊天、推荐反馈、偏好设置 |
| `/api/pet` | pet_bp | JWT | 宠物角色 CRUD、聊天、情感、互动、模型配置、模板 |

### Agent/Pet API 响应格式

Agent 和 Pet 路由使用统一响应格式：
```json
{"code": 0, "message": "success", "data": {...}}
```

其他路由直接返回 JSON 对象（无统一包装）。

---

## 数据模型

### 核心表

| 表名 | 模型 | 说明 |
|---|---|---|
| `users` | User | 用户认证, is_admin, is_active |
| `garments` | Garment | 服饰信息, 图片路径, 归属 user_id |
| `conversations` | Conversation | Agent 对话会话, status(active/archived) |
| `messages` | Message | 对话消息, role(user/assistant), type(text/recommendation/clarification) |
| `user_preferences` | UserPreference | 用户偏好, 5 类(style/color/occasion/season/brand), 3 来源(conversation/manual/feedback) |
| `recommendations` | Recommendation | 推荐记录, garment_ids(JSON), feedback(liked/disliked), is_fallback |

### 关系

- User → Garment (1:N, cascade delete)
- User → Conversation (1:N)
- User → UserPreference (1:N)
- User → Recommendation (1:N)
- Conversation → Message (1:N, cascade delete)
- Conversation → Recommendation (1:N)
- Message → Recommendation (1:1)
- Message → UserPreference (1:N, source_message)

---

## AI 系统

### 1. 视觉分析 (utils/ai_analyzer.py)
- 通义千问 VL 模型分析服饰图片
- 自动识别：类别、品牌、颜色、季节等属性
- 通过 `/api/garments/analyze` 触发

### 2. 穿搭推荐 (utils/outfit_recommender.py)
- **AI 推荐**: 结合天气 + 衣橱 → 通义千问生成推荐
- **图片推荐**: 发送实际图片给 AI 分析颜色/款式
- **规则推荐**: LLM 不可用时的兜底方案

### 3. 智能顾问 Agent (services/)
- **对话式**: 多轮对话理解用户需求
- **LLM 后端**: OpenAI 兼容 API (可配 openai/qwen 等)
- **结构化输出**: JSON 格式 (type/message/items/follow_up/extracted_preferences)
- **偏好学习**: 从对话和反馈中自动提取偏好
- **兜底机制**: FallbackService 提供规则推荐

### Agent LLM 配置

通过环境变量配置：
- `OPENAI_API_KEY`: API 密钥
- `OPENAI_API_BASE`: API 地址 (默认 OpenAI)
- `OPENAI_MODEL`: 模型名 (默认 gpt-3.5-turbo)
- `LLM_TIMEOUT`: 超时秒数 (默认 60)

### 旧版 AI 配置 (通义千问)

通过 config.py 配置：
- `AI_ENABLED`: 是否启用
- `AI_API_URL`: DashScope API
- `AI_API_KEY`: 通义千问密钥
- `AI_MODEL`: qwen-vl-plus

---

## 认证机制

- **JWT** (Flask-JWT-Extended)
- Token 存 `localStorage`
- 前端 Axios 拦截器自动附加 `Authorization: Bearer {token}`
- 401 响应自动跳转登录页
- Token 有效期: 7 天 (604800 秒)
- 默认管理员: `admin` / `admin123` (首次启动自动创建)

---

## 开发环境

### 启动后端
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # 编辑配置
python run.py          # http://localhost:5000
```

### 启动前端
```bash
cd frontend
npm install
npm run dev            # http://localhost:3000 (代理 /api → :5000)
```

### Docker 部署
```bash
cp .env.example .env   # 编辑配置
docker compose up -d --build
# 访问 http://localhost
```

---

## 编码约定

### 后端 (Python)
- Flask 应用工厂模式 (`create_app()`)
- Blueprint 路由组织, 按功能模块拆分
- SQLAlchemy ORM, 模型定义 `to_dict()` 方法
- Services 层封装业务逻辑 (非 route 直接写)
- 环境变量驱动配置 (`python-dotenv`)
- 无测试框架 (暂无 tests/)
- 无 linter 配置 (有 `.ruff_cache/` 但无 `ruff.toml`)

### 前端 (JavaScript)
- Vue 3 Composition API (Options API 也有)
- Pinia 状态管理
- Axios 封装 API 层 (`src/api/`)
- Vite 构建, `@` 别名指向 `src/`
- 无 TypeScript
- 无 ESLint/Prettier 配置
- 无测试框架

### 响应格式不统一
- Agent 路由: `{"code": 0, "message": "...", "data": {...}}`
- 其他路由: 直接 JSON 对象 `{"garments": [...], "total": N}`

---

## 功能模块

### 已实现
- ✅ 用户认证 (登录/登出/密码修改)
- ✅ 管理员功能 (用户管理/账号创建/密码重置)
- ✅ 服饰管理 (图片上传/CRUD/AI 分析)
- ✅ 服饰浏览 (筛选/搜索/分类/统计)
- ✅ 天气查询 (和风天气/OpenWeatherMap)
- ✅ AI 穿搭推荐 (天气驱动 + 图片分析)
- ✅ 规则兜底推荐
- ✅ 智能穿搭顾问 Agent (对话式推荐)
- ✅ 用户偏好系统 (自动提取 + 手动设置 + 反馈学习)
- ✅ 推荐反馈 (liked/disliked)
- ✅ Docker 一键部署

### 实施中
- 🔄 数据存储/记忆/RAG 系统

### 已实现（新）
- ✅ 衣橱宠物 NPC 系统 (性格/情感/记忆/可配置 LLM)
- ✅ 全局悬浮宠物组件 (拖拽/动画/聊天面板)
- ✅ 角色创建向导 (预设模板 + 自定义性格)
- ✅ PAD 情感引擎 (触发/衰减/心情派生)
- ✅ 宠物长期记忆 (ChromaDB 向量检索)
- ✅ 多模型路由 (每角色可配不同 LLM)
- ✅ 非对话互动 (摸摸/喂食/玩耍)

---

## 缓存与 RAG 系统

> 状态: 实施中

### 架构概要

```
Frontend → Store TTL Cache + localStorage Persistence
Backend  → Redis (Cache) + ChromaDB (Vectors) + MySQL (Data)
```

### 新增基础设施

| 组件 | 说明 |
|---|---|
| Redis 7 | 缓存层 — 天气/偏好/衣橱/LLM 语义缓存 |
| ChromaDB | 嵌入式向量数据库 — Garment/推荐/对话向量化 |
| Flask-Caching | Redis 后端缓存集成 |

### 新增数据模型

| 表/字段 | 说明 |
|---|---|
| garments.color/style/material/features | AI 分析结果结构化存储 |
| garments.ai_metadata (JSON) | 完整 AI 分析原始结果 |
| garments.embedding_id | ChromaDB 向量 ID |
| conversation_summaries | 对话摘要表 (滑动窗口 + 自动摘要) |

### 新增 Services

| 文件 | 说明 |
|---|---|
| `backend/app/services/cache_service.py` | Redis 缓存管理 (天气/偏好/衣橱) |
| `backend/app/services/embedding_service.py` | Embedding 生成 (OpenAI-compatible API) |
| `backend/app/services/rag_service.py` | ChromaDB RAG 检索 + 上下文构建 |
| `backend/app/services/memory_service.py` | 对话记忆管理 (窗口 + 摘要) |

### 环境变量 (新增)

| 变量 | 说明 | 默认值 |
|---|---|---|
| `REDIS_URL` | Redis 连接地址 | `redis://localhost:6379/0` |
| `CHROMA_PERSIST_DIR` | ChromaDB 持久化目录 | `./chroma_db` |
| `EMBEDDING_MODEL` | Embedding 模型名 | `text-embedding-v3` |
| `CACHE_WEATHER_TTL` | 天气缓存 TTL (秒) | `21600` (6h) |
| `CACHE_PREFS_TTL` | 偏好缓存 TTL (秒) | `3600` (1h) |
| `MEMORY_WINDOW_SIZE` | 对话滑动窗口大小 | `6` |
| `SEMANTIC_CACHE_THRESHOLD` | 语义缓存余弦阈值 | `0.90` |

---

## 关键文件速查

| 需要 | 看这里 |
|---|---|
| 技术架构总览 | `docs/architecture.md` |
| API 接口参考 | `docs/api-reference.md` |
| 数据模型参考 | `docs/data-models.md` |
| AI 技术详解 | `docs/ai-technologies.md` |
| 部署指南 | `DEPLOY.md` |
| 添加新 API 路由 | `backend/app/routes/` + `routes/__init__.py` 注册 |
| 添加新数据模型 | `backend/app/models/` + `models/__init__.py` 导出 |
| 修改 AI 提示词 | `backend/app/services/prompts.py` |
| 修改 LLM 调用 | `backend/app/services/llm_service.py` |
| 修改推荐逻辑 | `backend/app/services/agent_service.py` 或 `utils/outfit_recommender.py` |
| 前端添加页面 | `frontend/src/views/` + `router/index.js` |
| 前端状态管理 | `frontend/src/store/` |
| 前端 API 调用 | `frontend/src/api/` |
| 缓存服务 | `backend/app/services/cache_service.py` |
| Embedding 服务 | `backend/app/services/embedding_service.py` |
| RAG 检索 | `backend/app/services/rag_service.py` |
| 对话记忆 | `backend/app/services/memory_service.py` |
| 宠物角色管理 | `backend/app/services/pet/persona_service.py` |
| 宠物情感引擎 | `backend/app/services/pet/emotion_engine.py` |
| 宠物记忆引擎 | `backend/app/services/pet/memory_engine.py` |
| 宠物 Prompt 构建 | `backend/app/services/pet/npc_prompt_builder.py` |
| 宠物 LLM 路由 | `backend/app/services/pet/npc_llm_router.py` |
| 宠物对话编排 | `backend/app/services/pet/pet_agent_service.py` |
| 宠物 API 路由 | `backend/app/routes/pet.py` |
| 宠物数据模型 | `backend/app/models/pet.py` |
| 前端宠物组件 | `frontend/src/components/pet/FloatingPet.vue` (顶层容器) |
| 前端宠物状态 | `frontend/src/store/pet.js` |
| 前端宠物 API | `frontend/src/api/pet.js` |
| 环境变量配置 | `backend/config.py` + `.env.example` + `docker-compose.yml` |
| 数据库迁移 | `backend/migrations/` (flask db migrate/upgrade) |
