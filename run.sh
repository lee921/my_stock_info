#!/usr/bin/env bash
# 启动后端（同时托管前端构建产物）。
#
# 用法：
#   ./run.sh              # 前台启动，Ctrl+C 停止
#   ./run.sh --reload     # 开发模式，代码变更自动重载
#   ./run.sh --stop       # 停止已在运行的服务
#
# 数据目录默认为 ~/.local/share/stock_flow（嵌入式 PostgreSQL）。
set -euo pipefail
cd "$(dirname "$0")"

HOST=${HOST:-127.0.0.1}
PORT=${PORT:-8000}
PID_FILE=/tmp/stockflow-api.pid

if [ "${1:-}" = "--stop" ]; then
  if [ -f "$PID_FILE" ] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    kill "$(cat "$PID_FILE")" && rm -f "$PID_FILE" && echo "已停止服务"
  else
    echo "没有运行中的服务"
  fi
  exit 0
fi

if [ ! -d .venv ]; then
  echo "首次运行：创建虚拟环境并安装依赖"
  ~/.local/bin/uv venv .venv
  ~/.local/bin/uv pip install --python .venv/bin/python -r requirements.txt
fi

if [ ! -d frontend/dist ]; then
  echo "提示：未检测到 frontend/dist，界面不可用。"
  echo "      请执行：cd frontend && npm install && npm run build"
fi

ARGS=(app.main:app --host "$HOST" --port "$PORT")
[ "${1:-}" = "--reload" ] && ARGS+=(--reload)

echo "启动：http://${HOST}:${PORT}   接口文档：http://${HOST}:${PORT}/docs"
exec .venv/bin/python -m uvicorn "${ARGS[@]}"
