# 板块与概念资金流动监控系统

面向 A 股**行业板块**与**概念板块**的资金流向监控系统：以板块为主线，
以股票为关联对象，以资金流向为分析指标，支持从板块下钻到成分股。

- 数据源：东方财富网网页端公开行情接口（封装在独立适配层）
- 后端：Python 3.11+ / FastAPI / SQLAlchemy / PostgreSQL
- 调度：APScheduler（交易时段分级采集）
- 前端：Vue 3 / ECharts（深色金融终端风格）

## 快速开始

```bash
./run.sh                  # 首次会自动建虚拟环境、装依赖并启动
```

首次启动后，在另一个终端初始化数据：

```bash
.venv/bin/python scripts/init_sectors.py            # 采集板块列表与当日资金
.venv/bin/python scripts/sync_constituents.py       # 同步全部板块成分股
.venv/bin/python scripts/backfill_concept_flow.py   # 回补概念板块 20 日历史资金
.venv/bin/python scripts/collect_minute.py          # 采集分钟级行情（需 push2his 可访问）
```

打开 <http://127.0.0.1:8000> 查看界面，<http://127.0.0.1:8000/docs> 查看 API 文档。

## 目录结构

```
app/
├── core/              配置、数据库、缓存、日志、静态文件托管
├── sources/eastmoney/ 数据源适配层（请求、限速、重试、字段标准化）
├── models/            数据模型
├── repositories/      数据库读写（幂等、批量分块、关系同步）
├── collectors/        采集任务
├── services/          业务逻辑（资金窗口、排名、分析）
├── schemas/           API 响应契约
├── api/               HTTP 路由
└── scheduler/         定时任务与交易时段
frontend/              Vue 3 前端
scripts/               初始化 / 同步 / 回补 / 质检脚本
doc/                   模块设计文档（逐模块说明功能与实现）
tests/                 单元与接口测试
```

详细设计见 [doc/README.md](doc/README.md)。

## 测试

```bash
.venv/bin/python -m pytest tests -q
```

测试覆盖：资金窗口计算（累计值取差、覆盖不足不臆造、日频不当作分钟窗口）、
贡献度口径保护、API 契约与路由。

## 重要说明

- **金额单位**：数据库统一存人民币元；历史报表（万元）在适配层换算为元。
- **资金口径**：东方财富的「主力资金」是依据成交特征分类统计的结果，
  不等同于真实机构资金流向，也不构成投资建议。
- **板块重叠**：行业与概念板块成分股存在重叠，各板块净流入不可简单相加。
- **数据源稳定性**：东方财富网页接口并非正式开放 API，含多域名重试与降级；
  分钟级资金接口在部分网络环境下不可用，此时窗口指标会显示「数据不足」而非填充虚假值。
