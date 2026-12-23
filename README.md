# AI 聊天助手

类似 DeepSeek 网页版的个人聊天助手。React 前端（`qian/`）+ FastAPI 后端（`hou/`）+ MySQL。

功能：简单登录、Markdown 流式输出、深度思考折叠展示、会话管理、模型切换、停止/重新生成。

设计文档见 `规格设计.md`，实施计划见 `实施计划.md`。

## 环境要求

- Python 3.11+（已验证 3.14）
- Node 18+（已验证 24）
- MySQL 8.x（本机 phpstudy 自带的 MySQL 8.0.12 即可）

## 启动步骤（VS Code）

用 VS Code 打开文件夹 `D:\Desktop\aihelp`，开两个终端（`Ctrl+Shift+`` `）。

### 第 0 步：准备数据库（只做一次）

1. 在 phpstudy 面板启动 MySQL。
2. 用任意 MySQL 客户端（phpstudy 的数据库工具或命令行）执行：

```sql
CREATE DATABASE IF NOT EXISTS aihelp CHARACTER SET utf8mb4;
```

### 终端 1 —— 后端（hou）

```powershell
cd hou
python -m pip install -r requirements.txt   # 首次运行
copy .env.example .env                       # 首次运行（PowerShell 用 Copy-Item .env.example .env）
notepad .env                                 # 按下表填写配置
python -m uvicorn app.main:app --port 8000
```

`.env` 必填项：

| 键 | 填什么 |
|---|---|
| `LLM_BASE_URL` | 你的服务商 baseurl（一般以 `/v1` 结尾） |
| `LLM_API_KEY` | 你的 apikey |
| `LLM_MODELS` | 模型列表 JSON，把 `id` 换成你服务商的真实模型名；会思考的模型标 `"reasoning": true` |
| `AUTH_USERNAME` / `AUTH_PASSWORD` | 登录账号密码（自己定） |
| `JWT_SECRET` | 随便一串长随机字符 |
| `DB_PASSWORD` | 你的 MySQL root 密码（phpstudy 默认常为 root） |

> 深度思考兼容说明：后端自动识别 `reasoning_content` / `reasoning` / `thinking` 三种思考字段。
> 若你的服务商要求显式开启思考，在对应模型配置里加 `"extra_body": {"enable_thinking": true}`
> （具体参数名看服务商文档）；也可用 `"reasoning_field": "字段名"` 强制指定。

后端起在 http://127.0.0.1:8000，首次启动自动建表。

### 终端 2 —— 前端（qian）

```powershell
cd qian
npm install        # 首次运行
npm run dev
```

浏览器打开 **http://localhost:5173**，用 `.env` 里设的账号密码登录即可。

## 测试

```powershell
cd hou
python -m pytest tests/          # 后端 41 项（SQLite + 假上游，不需要 MySQL/网络）

cd ../qian
npm test                         # 前端 SSE 解析器单测
npm run build                    # 类型检查 + 生产构建
```

## 验收清单（对照规格 §15，起好服务后逐条试）

1. 错误密码被拒；正确登录后刷新仍保持；token 过期自动回登录页
2. 未带 token 访问数据接口 → 401
3. 发消息逐字流式；代码块/表格渲染与高亮正常
4. 推理模型：思考在灰色折叠块流式出现，正文开始自动折叠，可手动展开
5. 流式中点"停止"：定格标"已停止"，刷新后部分内容仍在
6. 新建/切换/重命名/删除会话；删除有确认；刷新历史不丢
7. 切换模型后下一条回答用新模型且标注正确
8. 重新生成替换旧回答；key 改错有明确错误提示并可重试
9. 浏览器网络面板与前端代码中看不到 apikey

## 目录结构

```
aihelp/
├── hou/                  # FastAPI 后端
│   ├── app/
│   │   ├── main.py       # 入口（lifespan 建表、挂路由）
│   │   ├── config.py     # .env 配置
│   │   ├── auth.py       # JWT + 登录限流
│   │   ├── models.py     # ORM：conversation / message
│   │   ├── routers/      # auth / models / conversations / chat
│   │   └── services/     # llm.py 上游兼容层、chat_stream.py SSE 编排
│   ├── tests/            # pytest（41 项）
│   └── .env.example
├── qian/                 # React 前端
│   └── src/
│       ├── pages/        # Login / Chat
│       ├── components/   # Sidebar / MessageList / MessageItem / MarkdownView /
│       │                 # ReasoningBlock / Composer / ModelPicker / RequireAuth
│       ├── stores/       # auth / chat（Zustand）
│       ├── api/          # fetch 封装 + token 管理
│       └── utils/sse.ts  # SSE 解析器
├── 规格设计.md
└── 实施计划.md
```