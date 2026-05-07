# Text2SQL System Prototype

这是一个面向 **Text2SQL / NL-SQL 案例库建设** 的原型项目。它对应 `计划书.md` 中推荐的 MVP 路线：先不要让大模型自由生成 SQL，而是先整理业务元数据，再用模板和校验规则生成一批高质量、可扩展、可检索的 NL-SQL 对。

当前仓库已经实现第一条离线链路：

1. 用 JSON 描述数据库 schema、字段、表关系和业务指标。
2. 基于问题类型模板生成 SQL。
3. 对 SQL 做基础安全校验、表字段校验和 join path 校验。
4. 为每条 SQL 生成多种自然语言问法。
5. 导出 JSONL 格式的 NL-SQL 案例库初版。
6. 连接 MySQL 执行案例 SQL，并生成执行质量报告。

## 你现在没有数据，应该怎么做

如果你现在什么都没有，连真实数据库和业务数据都没有，不要先做大模型、不做向量库、不做复杂前端。第一阶段的目标应该是：**先造出一套可演示、可验证、可替换为真实业务的最小数据资产**。

推荐按下面 6 步推进。

### 第 1 步：先定一个模拟业务域

先选择一个最容易理解的业务场景，例如电商销售分析。不要一开始做“通用 Text2SQL”，范围太大。

本项目当前默认用电商域：

- `users`：用户表
- `orders`：订单表
- `order_items`：订单明细表
- `products`：商品表

这 4 张表已经写在 [config/schema.json](config/schema.json) 中。它们不是为了模拟完整业务，而是为了让生成链路先跑起来。

### 第 2 步：先写 schema，不急着造数据

Text2SQL 的第一资产不是数据行，而是 schema 和业务口径。没有真实数据时，也可以先写：

- 表名
- 字段名
- 字段类型
- 字段含义
- 主键
- 外键或隐式关联
- 常用枚举值
- 常用时间字段
- 常用聚合字段
- 敏感字段标记

本项目用 `config/schema.json` 管理这些信息。最小格式示例：

```json
{
  "database": "sales_dw",
  "dialect": "postgres",
  "tables": [
    {
      "name": "orders",
      "comment": "订单事实表",
      "primary_key": "order_id",
      "columns": [
        {"name": "order_id", "type": "bigint", "semantic_type": "id", "comment": "订单 ID"},
        {"name": "pay_amount", "type": "decimal", "semantic_type": "measure", "comment": "支付金额"},
        {"name": "pay_time", "type": "timestamp", "semantic_type": "time", "comment": "支付时间"}
      ]
    }
  ],
  "relationships": []
}
```

### 第 3 步：定义 3 到 5 个核心指标

没有指标口径，Text2SQL 很容易生成看似正确但业务含义错误的 SQL。先定义最小指标集：

- `GMV`：`SUM(orders.pay_amount)`
- `订单数`：`COUNT(DISTINCT orders.order_id)`
- `购买件数`：`SUM(order_items.quantity)`

这些指标已经写在 [config/metrics.json](config/metrics.json)。最小格式示例：

```json
{
  "name": "GMV",
  "aliases": ["成交额", "销售额", "支付金额"],
  "expression": "SUM(orders.pay_amount)",
  "base_table": "orders",
  "required_columns": ["orders.pay_amount", "orders.pay_time"],
  "default_time_column": "orders.pay_time",
  "default_filters": ["orders.order_status = 'PAID'"],
  "groupable": true,
  "trendable": true
}
```

### 第 4 步：先生成 NL-SQL 案例库

即使没有真实数据，也可以先生成“结构正确”的 NL-SQL 案例，用来验证：

- SQL 是否引用了存在的表和字段
- JOIN 路径是否来自 schema graph
- 指标口径是否统一
- 自然语言问法是否能覆盖真实用户表达
- 案例库 JSONL 结构是否适合后续检索

当前仓库已经生成了一版文件：

```text
data/generated/nl_sql_cases.jsonl
```

每一行是一条案例：

```json
{
  "id": "case_000001",
  "question": "查询 2024 年的 GMV。",
  "sql": "SELECT ...",
  "tables": ["orders"],
  "columns": ["orders.pay_amount", "orders.pay_time"],
  "metrics": ["GMV"],
  "question_type": "metric_total",
  "difficulty": "L2",
  "validated": true
}
```

### 第 5 步：再补一份 MySQL 模拟数据

当 schema 和 SQL 生成链路稳定后，再补模拟数据。本项目现在选用 **MySQL 8.x** 作为第一版演示数据库，原因是它主流、部署简单、中文资料多，也更贴近很多公司里的业务数据库环境。

模拟数据建议规模：

- `users`：100 到 1000 行
- `products`：50 到 200 行
- `orders`：1000 到 10000 行
- `order_items`：2000 到 30000 行

模拟数据必须满足：

- 主键唯一
- 外键能关联上
- 时间字段有合理分布
- 枚举值来自 schema 中的 `sample_values`
- 支付金额、购买件数不能全是随机噪声

当前已经提供 MySQL 初始化脚本：

```text
database/mysql/001_init_sales_dw.sql
```

它会创建：

```text
sales_dw
├── users
├── products
├── orders
└── order_items
```

并插入一批覆盖 2024 年、不同城市、渠道、品类和订单状态的演示数据。后续 SQL 校验器就可以从“静态校验”升级为“执行校验”。

### 第 6 步：最后才接真实数据库

当本地模拟链路跑通后，再接真实数据库。接入真实数据库前，需要准备：

- 只读账号
- 数据库连接串
- 目标 schema 清单
- 脱敏规则
- 查询超时限制
- 禁止写操作的安全规则
- SQL 执行日志

真实数据库接入建议放在第二阶段，不要阻塞当前 MVP。

## 当前项目状态

已完成：

- 项目 Python 包结构
- 示例 schema 配置
- 示例指标配置
- schema graph 路径查找
- SQL 模板渲染
- SQL 基础校验
- 自然语言问题生成
- JSONL 案例导出
- MySQL 建库建表和种子数据 SQL
- MySQL SQL 执行校验 CLI
- 执行质量报告 CLI

尚未完成：

- 向量检索
- 在线 Text2SQL API
- Web 测试页面

## 安装与运行

当前机器的 `python` 命令可能指向 Windows Store 占位入口，直接运行会失败。推荐先使用 `uv`。

检查 `uv`：

```powershell
uv --version
```

生成 NL-SQL 案例：

```powershell
uv run --no-dev python -m text2sql_system.cli.generate_cases --output data/generated/nl_sql_cases.jsonl
```

如果要连接 MySQL 执行 SQL，需要启用 `mysql` 可选依赖：

```powershell
uv run --extra mysql python -m text2sql_system.cli.execute_cases --limit 5
```

基于执行结果生成质量报告：

```powershell
uv run --no-dev python -m text2sql_system.cli.report_execution
```

检索本地 NL-SQL 案例：

```powershell
uv run --no-dev python -m text2sql_system.cli.search_cases "2024年每月GMV" --top-k 5 --show-sql
```

如果你的 Python 已经正常安装，也可以运行：

```powershell
python -m text2sql_system.cli.generate_cases --output data/generated/nl_sql_cases.jsonl
```

或安装成命令：

```powershell
pip install -e .
text2sql-generate --output data/generated/nl_sql_cases.jsonl
```

## MySQL 环境准备

推荐使用 Docker 启动 MySQL 8。如果你已经安装了本机 MySQL，也可以直接跳过 Docker。

### 方式一：Docker 启动 MySQL

```powershell
docker run --name text2sql-mysql `
  -e MYSQL_ROOT_PASSWORD=Text2SQL_123456 `
  -e MYSQL_DATABASE=sales_dw `
  -p 3306:3306 `
  -d mysql:8.4
```

初始化表和数据：

```powershell
Get-Content database/mysql/001_init_sales_dw.sql | docker exec -i text2sql-mysql mysql -uroot -pText2SQL_123456
```

如果你更喜欢进入容器执行，也可以：

```powershell
docker cp database/mysql/001_init_sales_dw.sql text2sql-mysql:/tmp/001_init_sales_dw.sql
docker exec -it text2sql-mysql bash
mysql -uroot -pText2SQL_123456 < /tmp/001_init_sales_dw.sql
```

验证数据：

```sql
USE sales_dw;
SELECT COUNT(*) AS users_count FROM users;
SELECT SUM(pay_amount) AS gmv_2024
FROM orders
WHERE pay_time >= '2024-01-01'
  AND pay_time < '2025-01-01'
  AND order_status = 'PAID';
```

### 方式二：本机 MySQL

进入 MySQL：

```powershell
mysql -uroot -p
```

执行初始化 SQL：

```sql
SOURCE database/mysql/001_init_sales_dw.sql;
```

如果 `SOURCE` 找不到相对路径，请使用绝对路径。

### MySQL 连接信息建议

本地开发建议把连接信息写到本地配置文件。先复制模板：

```powershell
Copy-Item config/mysql.example.json config/mysql.local.json
```

然后按你的环境修改：

```json
{
  "host": "127.0.0.1",
  "port": 3306,
  "user": "root",
  "password": "Text2SQL_123456",
  "database": "sales_dw",
  "charset": "utf8mb4",
  "connect_timeout_seconds": 5,
  "read_timeout_seconds": 30,
  "max_execution_time_ms": 5000
}
```

`config/mysql.local.json` 已经被 `.gitignore` 忽略，适合放本机密码；`config/mysql.example.json` 是可提交的模板。后续接入 Python 时建议使用只读账号，不要长期使用 root。

### Python 连接 MySQL 执行 SQL

这一步的目标是把 `data/generated/nl_sql_cases.jsonl` 里的 SQL 真正发到 MySQL 执行，并把执行结果写回一个新的 JSONL 文件。

完整流程：

```text
NL-SQL JSONL
    ↓
读取每条 case
    ↓
静态 SQL 校验：只允许 SELECT、表字段存在、join path 合法
    ↓
连接 MySQL
    ↓
设置查询超时
    ↓
执行 SQL
    ↓
记录 execution_success、latency、row_count、preview rows
    ↓
输出 data/generated/nl_sql_cases.executed.jsonl
```

当前代码位置：

```text
src/text2sql_system/sql_execution/mysql_executor.py
src/text2sql_system/cli/execute_cases.py
```

#### 1. 安装 MySQL Python 依赖

项目使用 `PyMySQL`，它是纯 Python MySQL 驱动，适合 MVP。

```powershell
uv sync --extra mysql
```

也可以不提前同步，直接运行：

```powershell
uv run --extra mysql python -m text2sql_system.cli.execute_cases --limit 5
```

#### 2. 配置 MySQL 连接文件

复制模板：

```powershell
Copy-Item config/mysql.example.json config/mysql.local.json
```

然后编辑 `config/mysql.local.json`。

真实项目建议新建只读账号：

```sql
CREATE USER 'text2sql_ro'@'%' IDENTIFIED BY 'Text2SQL_ReadOnly_123456';
GRANT SELECT ON sales_dw.* TO 'text2sql_ro'@'%';
FLUSH PRIVILEGES;
```

然后把 `config/mysql.local.json` 改成：

```json
{
  "host": "127.0.0.1",
  "port": 3306,
  "user": "text2sql_ro",
  "password": "Text2SQL_ReadOnly_123456",
  "database": "sales_dw",
  "charset": "utf8mb4",
  "connect_timeout_seconds": 5,
  "read_timeout_seconds": 30,
  "max_execution_time_ms": 5000
}
```

如果需要临时覆盖配置文件，也可以继续使用环境变量：

```powershell
$env:MYSQL_HOST="127.0.0.1"
$env:MYSQL_USER="text2sql_ro"
$env:MYSQL_PASSWORD="Text2SQL_ReadOnly_123456"
```

#### 3. 确认 MySQL 已初始化

如果使用 Docker：

```powershell
docker ps
```

初始化 demo 数据：

```powershell
Get-Content database/mysql/001_init_sales_dw.sql | docker exec -i text2sql-mysql mysql -uroot -pText2SQL_123456
```

#### 4. 生成 NL-SQL 案例

```powershell
uv run --no-dev python -m text2sql_system.cli.generate_cases --output data/generated/nl_sql_cases.jsonl
```

#### 5. 执行前 5 条案例做冒烟测试

```powershell
uv run --extra mysql python -m text2sql_system.cli.execute_cases --limit 5
```

默认会读取：

```text
config/mysql.local.json
```

也可以指定其他配置文件：

```powershell
uv run --extra mysql python -m text2sql_system.cli.execute_cases --mysql-config config/mysql.example.json --limit 5
```

默认输入：

```text
data/generated/nl_sql_cases.jsonl
```

默认输出：

```text
data/generated/nl_sql_cases.executed.jsonl
```

输出文件会新增这些字段：

```json
{
  "execution_success": true,
  "avg_latency_ms": 12,
  "result_row_count": 1,
  "result_preview": [{"metric_value": "25122.00"}],
  "execution_error": null
}
```

#### 6. 执行全部案例

```powershell
uv run --extra mysql python -m text2sql_system.cli.execute_cases
```

#### 7. 生成执行质量报告

```powershell
uv run --no-dev python -m text2sql_system.cli.report_execution
```

默认输入：

```text
data/generated/nl_sql_cases.executed.jsonl
```

默认输出：

```text
data/generated/execution_report.json
```

报告会统计：

- 总案例数
- 执行成功率
- 平均耗时
- 最大耗时
- 平均结果行数
- 按问题类型统计成功率
- 按难度统计成功率
- 按指标统计成功率
- 错误类型汇总
- 失败案例明细

#### 8. 常见失败原因

如果连接失败，优先检查：

- Docker Desktop 是否运行。
- MySQL 容器是否运行。
- `3306` 端口是否映射。
- 环境变量里的密码是否正确。
- 是否已经执行 `001_init_sales_dw.sql`。

如果 SQL 执行失败，优先检查：

- `config/schema.json` 的 `dialect` 是否是 `mysql`。
- 生成 SQL 里是否还有 PostgreSQL 方言。
- 表名、字段名是否和 MySQL 初始化脚本一致。
- 当前 MySQL 用户是否只有 `SELECT` 权限。

## 目录结构

```text
config/
  schema.json              示例数据库 schema、字段、表关系
  metrics.json             示例业务指标、别名、SQL 口径
  mysql.example.json       MySQL 连接配置模板
  mysql.local.json         本机 MySQL 连接配置，不提交

database/
  mysql/
    001_init_sales_dw.sql   MySQL 建库、建表、索引、种子数据

data/
  generated/
    nl_sql_cases.jsonl     生成的 NL-SQL 案例库

src/text2sql_system/
  metadata/
    models.py              元数据 dataclass
    loader.py              JSON 配置加载
    schema_graph.py        表关系图和 join path

  sql_generation/
    templates.py           SQL skeleton 模板
    generator.py           SQL 生成器
    validator.py           SQL 静态校验器

  sql_execution/
    mysql_executor.py      MySQL 只读执行器

  nl_generation/
    question_generator.py  自然语言问法生成

  dataset/
    case_builder.py        NL-SQL 案例组装与 JSONL 写出

  cli/
    generate_cases.py      命令行入口
    execute_cases.py       执行案例并写回执行结果
    report_execution.py    生成执行质量报告
    search_cases.py        本地案例检索

  evaluation/
    execution_report.py    执行结果统计逻辑

  retrieval/
    local_index.py         轻量 BM25 / 关键词检索

  tasks.py                 默认生成任务

tests/
  test_sql_pipeline.py     基础测试
```

## 生成链路说明

当前生成流程是：

```text
config/schema.json
        ↓
加载表、字段、关系
        ↓
config/metrics.json
        ↓
加载指标口径
        ↓
tasks.py 构造生成任务
        ↓
sql_generation/generator.py 渲染 SQL
        ↓
sql_generation/validator.py 校验 SQL
        ↓
nl_generation/question_generator.py 生成问法
        ↓
dataset/case_builder.py 组装案例
        ↓
data/generated/nl_sql_cases.jsonl
```

当前 `config/schema.json` 的 `dialect` 已设置为 `mysql`，时间趋势 SQL 会使用 MySQL 兼容写法：

```sql
DATE_FORMAT(orders.pay_time, '%Y-%m-01')
```

而不是 PostgreSQL 的 `DATE_TRUNC`。

## 支持的问题类型

当前已支持：

| 类型 | 说明 | 复杂度 |
| --- | --- | --- |
| `metric_total` | 单指标汇总，例如“2024 年 GMV 是多少” | L2 |
| `time_trend` | 时间趋势，例如“2024 年每月 GMV 趋势” | L2 |
| `group_by_dimension` | 维度分组，例如“各城市 GMV” | L2 |
| `top_k` | Top-K 排名，例如“GMV 最高的前 10 个品类” | L2 |
| `detail_query` | 明细查询，例如“最近 10 条订单明细” | L1 |
| `conditional_filter` | 条件筛选，例如“北京用户最近订单” | L1 |
| `conditional_aggregation` | 条件聚合，例如“按城市统计已支付订单数” | L3 |
| `ratio_analysis` | 占比分析，例如“各城市退款订单占比” | L4 |

下一批建议扩展：

- `reverse_query`：反向查询，例如“没有下单的用户”
- `rank_analysis`：窗口函数排名
- `month_over_month`：环比
- `set_query`：集合查询，例如“买过手机但没买过家电的用户”

## 如何新增一张表

在 `config/schema.json` 的 `tables` 中添加表：

```json
{
  "name": "refunds",
  "comment": "退款事实表",
  "primary_key": "refund_id",
  "columns": [
    {"name": "refund_id", "type": "bigint", "semantic_type": "id", "comment": "退款 ID"},
    {"name": "order_id", "type": "bigint", "semantic_type": "id", "comment": "订单 ID"},
    {"name": "refund_amount", "type": "decimal", "semantic_type": "measure", "comment": "退款金额"},
    {"name": "refund_time", "type": "timestamp", "semantic_type": "time", "comment": "退款时间"}
  ]
}
```

再在 `relationships` 中添加关系：

```json
{
  "left_table": "orders",
  "left_column": "order_id",
  "right_table": "refunds",
  "right_column": "order_id",
  "type": "one_to_many"
}
```

## 如何新增一个指标

在 `config/metrics.json` 的 `metrics` 中添加：

```json
{
  "name": "退款金额",
  "aliases": ["退款额", "售后金额"],
  "expression": "SUM(refunds.refund_amount)",
  "base_table": "refunds",
  "required_columns": ["refunds.refund_amount", "refunds.refund_time"],
  "default_time_column": "refunds.refund_time",
  "default_filters": [],
  "groupable": true,
  "trendable": true
}
```

如果该指标需要和订单表关联，确保 `schema.json` 中存在合法 join path。

## 如何新增 SQL 模板

在 [src/text2sql_system/sql_generation/templates.py](src/text2sql_system/sql_generation/templates.py) 中添加模板：

```python
"detail_query": SqlTemplate(
    name="detail_query",
    difficulty="L1",
    sql_ops=("SELECT", "WHERE", "ORDER_BY", "LIMIT"),
    template="""
SELECT
    {select_columns}
{from_clause}
WHERE {where_clause}
ORDER BY {order_column} DESC
LIMIT {limit};
""",
)
```

然后在 [src/text2sql_system/tasks.py](src/text2sql_system/tasks.py) 中添加对应 `GenerationTask`。

## 近期开发路线

### 里程碑 1：零数据可运行

目标：没有真实数据库也能生成 NL-SQL 案例库。

已基本完成：

- schema 配置
- 指标配置
- SQL 生成
- SQL 静态校验
- NL-SQL JSONL 导出

### 里程碑 2：本地模拟数据

目标：使用 MySQL 演示库执行 SQL。

已具备初版能力：

1. 用 `database/mysql/001_init_sales_dw.sql` 初始化 MySQL。
2. 用 `config/mysql.local.json` 配置 MySQL 连接。
3. 用 `execute_cases.py` 执行 JSONL 案例。
4. 把 `execution_success` 从 `null` 改为真实布尔值。
5. 记录执行耗时、结果行数和预览结果。
6. 用 `report_execution.py` 生成执行质量报告。
7. 已扩展到 8 类问题类型，当前生成 72 条 NL-SQL 案例，MySQL 执行成功率 100%。

下一步建议：

1. 把失败样例单独输出为人工排查清单。
2. 增加查询日志表。
3. 接入 SQLGlot 做更强的 AST 校验。
4. 进入案例库检索原型。

## 推荐技术栈

第一版不要追求“大而全”。推荐一个主流、好招人、好部署的技术栈：

| 模块 | 推荐选择 | 说明 |
| --- | --- | --- |
| 主要开发语言 | Python 3.11+ | Text2SQL、数据处理、LLM/RAG 生态最成熟 |
| Web API | FastAPI | 主流、轻量、适合快速做服务化 |
| 业务数据库 | MySQL 8.x | 当前项目演示库，适合结构化业务数据 |
| ORM / SQL 执行 | SQLAlchemy + PyMySQL | 连接 MySQL、执行只读 SQL、管理超时 |
| SQL 解析 | SQLGlot | 做 SQL 方言、AST、静态校验和去重 |
| 配置格式 | JSON / YAML | schema、指标、模板配置先用文件管理 |
| 案例库文件 | JSONL | 简单、可审计、适合离线生成和增量追加 |
| 向量数据库 | Qdrant | 开源、部署简单、Python SDK 友好，适合 MVP |
| 关键词检索 | 本地 BM25 原型，后续 OpenSearch 或 Elasticsearch | 当前已实现轻量本地检索 |
| 大模型调用 | OpenAI Responses API 或兼容 OpenAI 的厂商 API | 统一封装成 LLM client，便于替换模型 |
| 前端原型 | Streamlit | 最快做测试页面 |
| 正式前端 | React + TypeScript | 如果后续要做正式产品界面 |
| 部署 | Docker Compose | MySQL、Qdrant、API 服务一起拉起 |

### 为什么向量数据库先选 Qdrant

Milvus、Qdrant、pgvector 都可以。第一版我建议选 Qdrant：

- 比 Milvus 轻一些，MVP 部署简单。
- 比 pgvector 更像专门的向量检索服务。
- Python SDK 成熟，和 FastAPI 集成很直接。
- 后期数据规模变大后，再评估 Milvus。

本地启动 Qdrant：

```powershell
docker run --name text2sql-qdrant `
  -p 6333:6333 `
  -p 6334:6334 `
  -d qdrant/qdrant:latest
```

### 大模型怎么调用

建议先封装一个统一接口：

```text
src/text2sql_system/llm/
├── base.py
├── openai_client.py
└── prompts/
```

后续所有 SQL 生成、自然语言改写、语义一致性检查都只调用这个接口，不在业务代码里散落具体厂商 SDK。

环境变量建议：

```text
OPENAI_API_KEY=你的 key
OPENAI_MODEL=按你的账号可用模型填写，例如偏复杂任务用高能力模型，批量改写用低成本模型
```

伪代码：

```python
from openai import OpenAI

client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])

response = client.responses.create(
    model=os.environ["OPENAI_MODEL"],
    input="把这个 SQL 改写成 5 种中文自然语言问法：SELECT ..."
)

print(response.output_text)
```

如果使用 DeepSeek、Qwen、智谱等兼容 OpenAI API 的服务，也建议保留同样的 client 抽象，只替换 `base_url`、`api_key` 和 `model`。

### 推荐 Docker Compose 目标形态

后续可以新增：

```text
docker-compose.yml
```

包含：

```text
mysql       业务演示库
qdrant      向量库
api         FastAPI Text2SQL 服务
web         Streamlit 测试页面，可选
```

第一阶段不用一次性写完，先把 MySQL 跑起来即可。

### 里程碑 3：案例库检索

目标：用户输入问题后，能从案例库召回相似 NL-SQL。

已具备初版能力：

1. 使用本地 JSONL 构建轻量检索索引。
2. 支持 BM25 风格关键词匹配。
3. 支持业务同义词扩展，例如 GMV、销售额、成交额。
4. 支持中文 n-gram 匹配，例如“北京用户”“退款率”。
5. 支持 schema / metric / question_type 元数据加权。
6. 输出 Top-K 相似案例、得分、SQL。

使用示例：

```powershell
uv run --no-dev python -m text2sql_system.cli.search_cases "北京用户最近订单" --top-k 5
uv run --no-dev python -m text2sql_system.cli.search_cases "各城市退款率" --top-k 5 --json
uv run --no-dev python -m text2sql_system.cli.search_cases "2024年每月GMV" --top-k 3 --show-sql
```

下一步建议：

1. 做简单 rerank，让 Top-K、筛选、趋势等意图排序更稳定。
2. 给 SQL 复用做基础参数替换。
3. 案例超过几百条后接 Qdrant 向量检索。

### 里程碑 4：在线原型

目标：提供一个最小 API 或 Streamlit 页面。

建议任务：

1. 输入自然语言问题。
2. 返回 Top-K 案例。
3. 展示推荐 SQL。
4. 展示 SQL 校验状态。
5. 如果接入本地数据库，展示执行结果。

## 推荐你现在的具体行动清单

按优先级做：

1. 安装或启动 MySQL 8。
2. 执行 `database/mysql/001_init_sales_dw.sql`。
3. 运行生成命令，确认 NL-SQL 仍能生成。
4. 抽查 `data/generated/nl_sql_cases.jsonl` 中的 SQL 是否符合 MySQL。
5. 复制 `config/mysql.example.json` 为 `config/mysql.local.json` 并填好连接信息。
6. 运行 Python MySQL 执行器，让每条 SQL 真正跑一次。
7. 生成 `data/generated/execution_report.json`。
8. 使用 `search_cases.py` 检索案例。
9. 再扩展问题类型和指标。
10. 最后接 Qdrant 和大模型。

如果没有真实业务，就继续用当前电商 demo，把它做完整。完整 demo 比空泛架构更有价值。

## 常见问题

### 没有真实数据，生成的 SQL 有意义吗？

有意义，但只完成了第一半：结构和语义口径校验。没有真实数据时，不能验证执行结果是否正确，所以后续必须补模拟数据或接真实数据库。

### 为什么不直接接大模型？

因为没有 schema、指标口径、join path 和校验规则时，大模型很容易生成“看起来像 SQL，但业务上错了”的答案。这个项目先建可控资产，再接大模型。

### 为什么不用向量数据库？

当前案例量很小，用 JSONL 和本地轻量检索就够。等案例量到几百或几千条后，再引入 Qdrant、OpenSearch 或 Elasticsearch。

### 当前 SQL 校验是不是完整？

不是。当前是基础静态校验，包括：

- 只允许 `SELECT`
- 禁止写操作和 DDL
- 校验表是否存在
- 校验字段是否存在
- 校验 JOIN 边是否合法

后续需要接入 SQLGlot、SQLFluff 和真实数据库执行校验。

## 当前限制

- SQL 模板数量较少。
- 自然语言问法是规则生成，不是 LLM 改写。
- 校验器不是完整 SQL parser。
- 本地检索已有初版，但还没有向量检索、rerank、API 和前端。

这些限制是刻意保留的。当前阶段先把最小链路跑通，然后逐步补齐。
