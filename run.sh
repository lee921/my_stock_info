#!/usr/bin/env bash
# 启动后端 API 服务。
# 用法：./run.sh [--reload]
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "首次运行：创建虚拟环境并安装依赖"
  ~/.local/bin/uv venv .venv
  ~/.local/bin/uv pip install --python .venv/bin/python -r requirements.txt
fi

exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 "$@"
