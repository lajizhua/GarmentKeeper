# GarmentKeeper - 智能衣橱管理系统

> **⚠️ 开发中声明：本项目仍处于个人开发学习阶段，功能和接口可能随时发生变化**

一款集 **AI 视觉分析、智能穿搭推荐、对话式 Agent、衣橱宠物 NPC** 于一体的个人衣橱管理平台。

## 功能特性

### 衣橱管理
- 服饰的增删改查，支持图片上传与预览
- 多维度筛选（分类、季节、关键词）、网格/列表视图切换
- 按分类、季节统计衣橱资产
- 批量删除操作

### AI 视觉分析
- 基于通义千问 VL（或 OpenAI 兼容 API）的服饰图片识别
- 自动提取分类、颜色、风格、材质、特征等属性
- AI 不可用时自动降级

### 智能穿搭推荐
- **天气驱动**：接入和风天气 / OpenWeatherMap，根据实时天气推荐穿搭
- **AI 推荐**：LLM 结合用户衣橱与偏好生成个性化建议
- **图片推荐**：分析实际衣物照片进行搭配
- **规则兜底**：AI 不可用时使用规则引擎快速推荐

### 对话式 Agent
- 多轮对话聊天界面，支持会话管理（创建、归档、删除）
- 自动偏好学习：从用户反馈中持续提取穿搭偏好
- 对话摘要：滑动窗口 + 自动摘要控制上下文长度
- 语义缓存：ChromaDB 向量存储，重复问题快速响应

### 衣橱宠物 NPC
- 可自定义的虚拟宠物角色（预设棉花糖/潮酷鸦/小火狐模板）
- LLM 驱动的个性化对话，支持独立配置模型
- 情感状态追踪与心情可视化（7种心情渐变 + 7种状态动画）
- 互动系统：摸摸、投喂、玩耍
- 记忆系统：宠物记住与用户的互动历史
- 悬浮组件 + 拖拽定位 + 移动端响应式适配

### 用户与管理
- JWT 认证（7天有效期），密码修改，个人资料管理
- 管理员面板：用户管理、账号创建、密码重置
- 健康检查接口

## 技术栈

### 后端
| 技术 | 用途 |
|------|------|
| Python 3.9+ / Flask 3.0 | Web 框架 |
| Flask-SQLAlchemy + PyMySQL | MySQL ORM |
| Flask-JWT-Extended | JWT 认证 |
| Redis + Flask-Caching | 缓存层 |
| ChromaDB | 向量存储 / 语义缓存 |
| OpenAI SDK (兼容) | LLM / Embedding 调用 |
| 通义千问 VL | 视觉分析 |
| Pillow | 图片处理 |
| Gunicorn | 生产 WSGI 服务器 |

### 前端
| 技术 | 用途 |
|------|------|
| Vue.js 3 | UI 框架 |
| Vue Router 4 | 路由 |
| Pinia | 状态管理 |
| Axios | HTTP 客户端 |
| Vite 5 | 构建工具 |

### 部署
| 技术 | 用途 |
|------|------|
| Docker + Docker Compose | 容器化 |
| Nginx | 反向代理 / 静态服务 |
| MySQL 8.0 | 关系型数据库 |
| Redis 7 | 缓存 |

## 快速开始

### 方式一：Docker 一键部署（推荐）

```bash
# 克隆项目
git clone https://github.com/lajizhua/GarmentKeeper.git
cd GarmentKeeper

# 复制并编辑环境配置
cp .env.example .env
# 编辑 .env，填写 AI_API_KEY、WEATHER_API_KEY 等

# 启动所有服务
docker compose up -d --build
```

或使用自动部署脚本（Linux 服务器）：

```bash
sudo bash deploy.sh
```

部署完成后访问 `http://localhost`。

### 方式二：本地开发

#### 环境准备

- Python 3.9+
- Node.js 18+
- MySQL 8.0+
- Redis 7+

#### 数据库

```sql
CREATE DATABASE garment_keeper CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

#### 后端

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt

cp .env.example .env
# 编辑 .env 配置数据库、API Key 等

python run.py
```

后端服务：http://localhost:5000

#### 前端

```bash
cd frontend
npm install
npm run dev
```

前端服务：http://localhost:3000

### 默认账号

- 用户名：`admin`
- 密码：`admin123`
- **请首次登录后立即修改密码**

## 环境变量配置

### 根目录 `.env`（Docker 部署用）

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| MYSQL_ROOT_PASSWORD | MySQL root 密码 | garment123 |
| SECRET_KEY | Flask 密钥 | - |
| JWT_SECRET_KEY | JWT 密钥 | - |

### 后端 `backend/.env`

| 变量名 | 说明 | 默认值 |
|--------|------|--------|
| SECRET_KEY | Flask 密钥 | dev-secret-key |
| JWT_SECRET_KEY | JWT 密钥 | jwt-dev-secret-key |
| DATABASE_URL | 数据库连接 URL | mysql+pymysql://root:password@localhost:3306/garment_keeper |
| UPLOAD_FOLDER | 图片上传目录 | uploads |
| MAX_CONTENT_LENGTH | 最大上传大小(字节) | 5242880 |
| JWT_ACCESS_TOKEN_EXPIRES | Token 有效期(秒) | 604800 |
| AI_ENABLED | 启用 AI 功能 | false |
| AI_API_URL | AI 视觉分析 API 地址 | (通义千问) |
| AI_API_KEY | AI 视觉分析 API Key | - |
| AI_MODEL | 视觉模型名称 | qwen-vl-plus |
| WEATHER_PROVIDER | 天气服务商 | qweather |
| WEATHER_API_KEY | 天气 API Key | - |
| OPENAI_API_KEY | LLM API Key（Agent/宠物） | - |
| OPENAI_API_BASE | LLM API 地址 | https://api.openai.com/v1 |
| OPENAI_MODEL | LLM 模型名称 | gpt-3.5-turbo |
| REDIS_URL | Redis 连接地址 | redis://localhost:6379/0 |
| CHROMA_PERSIST_DIR | ChromaDB 持久化目录 | ./chroma_db |
| EMBEDDING_MODEL | 向量模型名称 | text-embedding-v3 |

## API 概览

| 模块 | 路径前缀 | 说明 |
|------|----------|------|
| 认证 | `/api/auth` | 登录、用户信息、密码修改 |
| 服饰 | `/api/garments` | 衣物 CRUD、AI 分析、统计 |
| 推荐 | `/api/recommend` | 天气查询、穿搭推荐 |
| Agent | `/api/agent` | 对话管理、偏好学习、反馈 |
| 宠物 | `/api/pet` | 角色管理、聊天、互动、记忆 |
| 管理 | `/api/admin` | 用户管理（管理员） |

完整 API 文档见 [`docs/api-reference.md`](docs/api-reference.md)。

## 项目结构

```
GarmentKeeper/
├── backend/
│   ├── app/
│   │   ├── models/              # 数据模型
│   │   │   ├── user.py          # 用户
│   │   │   ├── garment.py       # 服饰
│   │   │   ├── conversation.py  # 对话 & 消息
│   │   │   ├── recommendation.py # 推荐 & 反馈
│   │   │   ├── preference.py    # 用户偏好
│   │   │   └── pet.py           # 宠物角色/情感/记忆
│   │   ├── routes/              # API 路由
│   │   │   ├── auth.py          # 认证
│   │   │   ├── garment.py       # 服饰管理
│   │   │   ├── recommend.py     # 穿搭推荐
│   │   │   ├── agent.py         # 对话 Agent
│   │   │   ├── pet.py           # 宠物 NPC
│   │   │   └── admin.py         # 管理后台
│   │   ├── services/            # 业务服务层
│   │   │   ├── agent_service.py # Agent 编排
│   │   │   ├── llm_service.py   # LLM 调用
│   │   │   ├── embedding_service.py # 向量化
│   │   │   ├── rag_service.py   # 语义检索/缓存
│   │   │   ├── memory_service.py # 对话记忆
│   │   │   ├── preference_service.py # 偏好学习
│   │   │   ├── cache_service.py # Redis 缓存
│   │   │   ├── fallback_service.py # 规则兜底
│   │   │   └── pet/             # 宠物 NPC 服务
│   │   │       ├── persona_service.py   # 角色管理
│   │   │       ├── pet_agent_service.py # 宠物对话
│   │   │       ├── emotion_engine.py    # 情感引擎
│   │   │       ├── memory_engine.py     # 记忆系统
│   │   │       ├── npc_llm_router.py    # LLM 路由
│   │   │       ├── npc_prompt_builder.py # 提示词构建
│   │   │       └── npc_response_parser.py # 响应解析
│   │   └── utils/               # 工具函数
│   │       ├── ai_analyzer.py   # AI 图片分析
│   │       ├── weather.py       # 天气服务
│   │       ├── outfit_recommender.py # 推荐引擎
│   │       └── file_handler.py  # 文件处理
│   ├── migrations/              # 数据库迁移
│   ├── config.py                # 配置
│   ├── run.py                   # 启动入口
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── api/                 # API 封装
│       ├── components/          # 通用组件
│       │   └── pet/             # 宠物 NPC 组件
│       ├── store/               # Pinia 状态管理
│       ├── views/               # 页面
│       └── router/              # 路由
├── docs/                        # 项目文档
│   ├── architecture.md          # 系统架构
│   ├── api-reference.md         # API 参考
│   ├── data-models.md           # 数据模型
│   └── ai-technologies.md       # AI 技术详解
├── mysql/init.sql               # 数据库初始化
├── docker-compose.yml           # Docker 编排
├── deploy.sh                    # 自动部署脚本
└── .env.example                 # 环境变量模板
```

## 文档

| 文档 | 说明 |
|------|------|
| [系统架构](docs/architecture.md) | 整体架构设计与技术选型 |
| [API 参考](docs/api-reference.md) | 完整的 API 接口文档 |
| [数据模型](docs/data-models.md) | 数据库表结构与关系 |
| [AI 技术详解](docs/ai-technologies.md) | AI 功能实现原理 |
| [部署指南](DEPLOY.md) | 详细部署与运维说明 |

## License

MIT
