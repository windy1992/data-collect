# 数据采集平台

可插拔的数据采集平台，pipeline 为「数据爬取 -> 数据解析 -> sink 入库」三段式，node 间通过 RabbitMQ 队列异步通信，配套 React 管理后台，支持定时调度与失败任务重试。

## 管理后台预览

启动后访问 http://localhost:5173 ，左侧菜单涵盖仪表盘、爬取器、解析器、入库器、采集管道、任务监控六个模块。

### 仪表盘

![仪表盘](./docs/screenshots/dashboard.png)

| 模块 | 说明 |
| --- | --- |
| 爬取器 | 配置 HTTP 传输层默认值（method / headers / timeout） |
| 解析器 | 配置 HTML / XML / JSON / Script 提取规则 |
| 入库器 | 配置 MySQL / ES 连接与目标表 |
| 采集管道 | 串联三者，配置 URL、请求上下文与调度 |
| 任务监控 | 查看任务状态、错误详情，支持失败重试 |

### 爬取器

![爬取器](./docs/screenshots/crawlers.png)

### 解析器

![解析器](./docs/screenshots/parsers.png)

### 入库器

![入库器](./docs/screenshots/sinkers.png)

### 采集管道

![采集管道](./docs/screenshots/pipelines.png)

### 任务监控

![任务监控](./docs/screenshots/tasks.png)

## 架构

```
APScheduler 定时 ──► crawl.queue ──► Crawler Worker ──► parse.queue ──► Parser Worker ──► sink.queue ──► Sinker Worker ──► MySQL/ES
                                         │                    │                    │
                                         └──── 失败落 tasks 表 (status=failed) ◄────┘
                                                          │
                                              重试 API 按 stage 重新投递队列
```

- 后端: FastAPI + SQLAlchemy + APScheduler + aio-pika
- 队列: RabbitMQ（`crawl.queue` / `parse.queue` / `sink.queue`）
- 元数据库: MySQL（保存 crawler/parser/sinker/pipeline 配置与 tasks 任务记录）
- 前端: React + TypeScript + Ant Design + Vite
- Sink 目标: MySQL、Elasticsearch（可扩展）

每类 node 通过注册表（`app/core/registry.py`）+ 工厂模式实现可插拔，按 `type` 字段动态实例化，新增类型只需实现基类并加 `@registry.register("xxx")`。

| Node | 类型 | 说明 |
| --- | --- | --- |
| Crawler | `http` | 兼容 GET/POST 等，配传输层默认 headers/timeout/encoding；params/body 由 pipeline/task 提供 |
| Parser | `html` | css/xpath 字段提取，支持列表项 `row_selector` |
| Parser | `xml` | xpath 提取 |
| Parser | `json` | jsonpath 提取 |
| Parser | `script` | 自定义受限 Python 脚本提取 |
| Sinker | `mysql` | 指定表 + 字段映射，批量 upsert |
| Sinker | `es` | 指定 index 批量写入 |

## 目录结构

```
backend/
  app/
    main.py            FastAPI 入口 (lifespan 启动调度器 / 声明队列)
    config.py          配置 (env)
    db/                database.py + models.py
    schemas/           Pydantic 模型
    api/               crawlers/parsers/sinkers/pipelines/tasks/meta 路由
    core/              registry.py (插件注册表) + mq.py (RabbitMQ 封装)
    crawler/           base.py + http_crawler.py
    parser/            base.py + html/xml/json/script_parser.py
    sinker/            base.py + mysql/es_sinker.py
    workers/           processors.py + runner.py + factory.py
    scheduler/         scheduler.py (APScheduler)
  alembic/             数据库迁移
frontend/              React + AntD 管理后台
docker-compose.yml     一键编排 mysql/rabbitmq/es/backend/worker/frontend
```

## 快速开始（Docker，推荐）

```bash
docker compose up --build
```

启动后：

- 管理后台: http://localhost:5173
- 后端 API 文档: http://localhost:8000/docs
- RabbitMQ 控制台: http://localhost:15672 (guest/guest)
- Elasticsearch: http://localhost:9200

`backend` 容器启动时会自动建表（开发模式 `init_db`），`worker` 容器运行三个队列消费者。

## 本地开发

### 后端

```bash
cd backend
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env   # 按需修改 MySQL / RabbitMQ 连接
# 需本地已运行 MySQL 与 RabbitMQ
uvicorn app.main:app --reload          # API + 调度器
python -m app.workers.runner           # 另开终端: 队列消费者
```

数据库迁移（可选，默认 `init_db` 已自动建表）：

```bash
cd backend
alembic revision --autogenerate -m "init"
alembic upgrade head
```

### 前端

```bash
cd frontend
npm install
npm run dev    # 默认 http://localhost:5173, 已代理 /api 到 8000
```

## 使用文档

管理后台图文操作说明见 [docs/使用文档.md](docs/使用文档.md)（访问 http://localhost:5173 ）。

## 使用流程

1. 「爬取器」新建一个 `http` crawler，只配传输层默认值，例如 config `{"method":"GET","timeout":30}`（不再放 params/body）。
2. 「解析器」新建一个 parser，选择类型并配置提取规则或脚本；可选 `spawn` 派生子任务到其它管道。
3. 「入库器」新建一个 sinker，配置连接与目标表/index。
4. 「采集管道」新建 pipeline：填入 URL 与「请求上下文」（params/body/headers），选择上面三个 node，配置调度，开启「启用调度」。
5. 调度器按周期向 `crawl.queue` 投递任务，依次流转 爬取->解析->入库；爬取时合并 crawler 默认 < pipeline.request < task.request。
6. 「任务监控」查看任务状态；失败任务点击「重试」会按失败所处 stage 重新投递；解析派生的子任务显示「来源任务」。

## 示例 pipeline

爬取一个返回 JSON 的接口并写入 MySQL：

- Crawler (`http`): `config = {"method": "GET", "timeout": 30}`
- Parser (`json`):
  ```json
  {
    "row_selector": "$.data.items[*]",
    "fields": { "id": "$.id", "title": "$.title", "price": "$.price" }
  }
  ```
- Sinker (`mysql`):
  - `target`: `products`
  - `conn_config`: `{"host":"mysql","port":3306,"user":"root","password":"root","database":"data_collect"}`
  - `field_map`: `{"id":"id","title":"title","price":"price"}`（目标表需含主键 `id` 以支持 upsert）
- Pipeline:
  - `url`: 目标接口地址
  - `request`: `{"params": {"page": 1}}`（业务请求参数，可被任务覆盖）
  - `schedule_type`: `interval`，`schedule_expr`: `300`（每 5 分钟）

使用 `script` 类型 parser 时，脚本可访问 `raw`（含 `content`/`status_code`/`headers`/`url`）以及 `json`、`re` 模块，须把入库记录列表赋值给 `result`；可选把派生子任务赋值给 `spawn_tasks`：

```python
data = json.loads(raw["content"])
result = [{"title": x["t"], "url": x["u"]} for x in data["list"]]
spawn_tasks = [{"pipeline_id": 2, "request": {"url": r["url"]}} for r in result]
```

## 失败与重试机制

- worker 处理任意 stage 异常时，将 task 标记 `status=failed`，记录 `stage` 与 `error`，并保存该 stage 的输入 `payload`（消息仍 ack，不进入死信循环）。
- 调用 `POST /api/tasks/{id}/retry` 或在前端点击「重试」，平台按 `stage` 把保存的 `payload` 重新投递到对应队列，从失败处继续执行，`retry_count` 自增。
