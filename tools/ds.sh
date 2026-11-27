#!/usr/bin/env bash
# DeepSeek 派活薄封装（3080 网页版 dsh）。用法：
#   tools/ds.sh start <task.md>            -> {"session_id","request_id"}
#   tools/ds.sh send  <session> <task.md>  -> {"session_id","request_id"}
#   tools/ds.sh wait  <session> <request>  -> 轮询到结束，输出 result JSON
#   tools/ds.sh status <session>
export DSH_DESKTOP_MCP_URL=http://127.0.0.1:3080/mcp
CLI=/x/Aiapp/dsh-mcp-control/cli/dsh-cli.mjs
CWD='X:\General-Project\Space-Ship'
case "$1" in
  start)  node $CLI start --cwd "$CWD" --task-file "$(cygpath -w "$2")" ;;
  send)   node $CLI send --session "$2" --task-file "$(cygpath -w "$3")" ;;
  status) node $CLI status --session "$2" ;;
  wait)   for i in $(seq 1 ${4:-90}); do
            out=$(node $CLI result --session "$2" --request "$3" --wait-ms 20000)
            echo "$out" | grep -q '"state":"\(running\|queued\)"' || { echo "$out"; exit 0; }
          done; echo "$out" ;;
  *) echo "usage: ds.sh start|send|wait|status ..." ; exit 2 ;;
esac
