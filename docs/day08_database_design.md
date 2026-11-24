# Day 08 数据库设计：最小 scans 表

> 日期：2026-11-13  
> 范围：只做数据库概念设计和建表草稿，不在今天启动 PostgreSQL。

## 一、设计目标

一次 URL 扫描会产生一条可追溯的记录。记录至少需要回答：

1. 这是哪一次扫描？
2. 用户最初提交了什么 URL？
3. 系统实际分析的是哪个规范化 URL？
4. 模型给出的风险概率是多少？
5. 最终业务标签是什么？
6. 请求来自 API 还是 CLI？
7. 使用的是哪个模型版本？
8. 记录什么时候创建？

## 二、最小 ER 图

第一版只保留 `scans` 一张业务表，避免为了展示外键而提前增加没有实际用途的表。

```mermaid
erDiagram
    SCANS {
        text scan_id PK
        text url_raw
        text url_canonical
        real risk_score
        text label_result
        text request_source
        text model_version
        timestamp created_at
    }
```

### 当前是否需要外键

当前最小版本只有 `scans` 一张表，没有第二个实体可供引用，因此暂不建立外键。

未来如果需要单独保存模型阈值、训练时间、指标文件等信息，可以增加 `models` 表，并让 `scans.model_version` 通过外键引用 `models.model_version`。在真正需要前，不提前增加这张表。

## 三、字段设计

| 字段 | 类型 | 规则 | 用途 |
| --- | --- | --- | --- |
| `scan_id` | `TEXT` | 主键，非空，服务端生成，不可复用 | 唯一标识一次扫描事件 |
| `url_raw` | `TEXT` | 非空，原样保存 | 保留用户真实输入，便于追溯 |
| `url_canonical` | `TEXT` | 非空 | 保存规范化后的分析对象 |
| `risk_score` | `REAL` | 非空，范围为 `0 <= risk_score <= 1` | 保存模型风险概率，用于排序和阈值判断 |
| `label_result` | `TEXT` | 非空，只允许 `normal` 或 `phishing` | 保存阈值映射后的业务结果 |
| `request_source` | `TEXT` | 非空，只允许 `api` 或 `cli` | 区分请求入口 |
| `model_version` | `TEXT` | 非空 | 追溯产生分数的模型 |
| `created_at` | `TIMESTAMP` | 非空，由服务端生成，统一按 UTC 写入 | 历史排序和审计 |

### 字段语义说明

- `scan_id` 对应一次扫描事件。同一个 URL 扫描两次，会保存两条记录。
- `url_raw` 不修改，`url_canonical` 只保存系统实际用于特征提取的规范化结果。
- `label` 保留给训练数据的真实监督标签，类型为整数：`1=钓鱼`、`0=正常`。
- `label_result` 只表示当前模型和业务阈值得出的预测结果，不能冒充真实标签。
- `risk_score` 缺失时不能填成 `0`。`NULL` 表示未知，`0` 表示模型算出了零风险。
- `request_source` 表示请求入口，不表示训练数据来源。
- `model_version` 记录本次预测使用的模型，便于复现和审计。
- `created_at` 由服务端授予，不信任客户端提交的时间。

## 四、建表草稿

以下是 PostgreSQL 建表草稿。Day 09 才会实际启动数据库并执行、调整和验证。

```sql
CREATE TABLE scans (
    scan_id TEXT PRIMARY KEY,
    url_raw TEXT NOT NULL,
    url_canonical TEXT NOT NULL,
    risk_score REAL NOT NULL
        CHECK (risk_score >= 0 AND risk_score <= 1),
    label_result TEXT NOT NULL
        CHECK (label_result IN ('normal', 'phishing')),
    request_source TEXT NOT NULL
        CHECK (request_source IN ('api', 'cli')),
    model_version TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

主键会自动附带唯一的索引，因此按 `scan_id` 查找单条记录已经有索引支持。

历史接口主要按创建时间倒序查询，因此额外建立：

```sql
CREATE INDEX idx_scans_created_at
    ON scans (created_at DESC);
```

不为当前没有查询需求的字段随意建立索引。索引会加快读取，但会占用空间并增加写入成本。

## 五、事务边界

当前最小版本一次扫描只插入一行 `scans` 记录。数据库仍会保证单条插入要么完整成功，要么失败，不会留下只写了一半的行。

当一次业务操作需要同时修改多张表时，才需要特别设计跨多条语句的事务。例如未来保存扫描记录和关联的局部解释结果时，两步应放在同一事务中：任何一步失败，就全部回滚。

## 六、暂不加入的字段

- `top_features`：当前 CLI 展示的是模型总体特征重要性，不是单条 URL 的局部贡献，暂时不能当作扫描解释保存。
- `request_id`：属于后续日志和审计任务，最小数据库版本暂不加入。
- URL 最大长度规则：Day 22 会统一设计输入安全限制，不在今天提前实现。

## 七、验收标准

- 能说明一行代表一次扫描事件，而不是一个唯一 URL。
- 能说明主键需要唯一、非空、稳定。
- 能说明 `NOT NULL`、`CHECK` 和默认值的区别。
- 能说明为什么 `risk_score` 缺失不能当成 `0`。
- 能说明当前一张表不需要外键，以及未来什么情况下需要。
- 能说明 `created_at` 索引服务于历史倒序查询。
- 能说明事务保证相关操作全部成功或全部回滚。
