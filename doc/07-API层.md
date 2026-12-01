# 07 API 层（`app/api/` + `app/schemas/`）

## 职责

HTTP 入口：参数校验、调用服务、转换成响应契约。**不写 SQL、不含业务规则。**

## 文件职责

| 文件 | 职责 |
| --- | --- |
| `api/deps.py` | 公共依赖（数据库会话） |
| `api/router.py` | 路由汇总挂载 |
| `api/v1/sectors.py` | 板块列表、详情、成分股、行情 |
| `api/v1/sector_flow.py` | 板块最新资金、历史资金 |
| `api/v1/rankings.py` | 净流入、净流出、增速排名 |
| `api/v1/generic_rankings.py` | 涨跌幅、占比、成交额排名 |
| `api/v1/stocks.py` | 股票详情、所属板块、共同成分股 |
| `api/v1/stock_flow.py` | 个股资金快照 |
| `api/v1/system.py` | 健康、统计、任务状态、数据新鲜度 |
| `api/v1/serializers.py` | dict → Pydantic 的公共转换 |
| `schemas/` | 响应契约模型 |

## 接口清单

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/sectors` | 板块列表（可按类型、关键词过滤） |
| GET | `/api/sectors/{code}` | 板块详情 |
| GET | `/api/sectors/{code}/stocks` | 完整成分股 |
| GET | `/api/sectors/{code}/quote` | 最新行情 |
| GET | `/api/sectors/{code}/money-flow` | 最新资金 + 窗口增量 |
| GET | `/api/sectors/{code}/money-flow/history` | 历史资金序列 |
| GET | `/api/sectors/{code}/trend` | 多周期趋势（1m/5m/15m/30m/daily） |
| GET | `/api/sectors/intraday/availability` | 分钟级数据可用性 |
| GET | `/api/sectors/ranking/inflow` | 主力净流入排名 |
| GET | `/api/sectors/ranking/outflow` | 主力净流出排名 |
| GET | `/api/sectors/ranking/acceleration` | 资金增速排名 |
| GET | `/api/sectors/ranking/change` | 涨跌幅排名 |
| GET | `/api/sectors/ranking/ratio` | 资金流入占比排名 |
| GET | `/api/sectors/ranking/amount` | 成交额排名 |
| GET | `/api/stocks/{code}` | 股票详情（含所属板块） |
| GET | `/api/stocks/{code}/sectors` | 股票所属板块 |
| GET | `/api/stocks/{code}/money-flow` | 个股资金快照 |
| GET | `/api/stocks/cons/intersection` | 多板块共同成分股 |
| GET | `/api/system/health` | 健康检查 |
| GET | `/api/system/stats` | 数据统计 |
| GET | `/api/system/jobs` | 采集任务状态 |
| GET | `/api/system/freshness` | 数据新鲜度 |

## 契约设计约定

- 金额统一为人民币元，前端负责换算「万/亿」。
- 明确区分行情时点 `record_time`、数据源更新时间 `source_time`、采集时间 `collected_at`。
- 返回 `data_source` 与 `source_time`，方便前端显示数据新鲜度。
- 无数据时返回 200 + `message` 说明原因，而不是 404 或空对象；只有「资源不存在」才 404。
- 排序/分页参数带上下界校验（`Query(ge=..., le=...)`）。

## 为什么拆成 `rankings.py` 和 `generic_rankings.py`

净流入/净流出/增速与涨跌幅/占比/成交额同属排名，但前者是资金核心视角、后者是辅助视角，
拆成两个文件保持「一个文件一个关注点」，公共的 dict→响应转换放在 `serializers.py`。
