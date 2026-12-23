#!/usr/bin/env bash
# pre-mcp-local-guard.sh — PreToolUse hook (matcher: mọi tool MCP). Tool MCP chạy lệnh hoặc ghi tệp cục bộ đi qua đúng luật
# của Bash và Edit (ADR-0184, R-41): `mcp_local.py` đọc tham số thành payload tương đương, từng payload chạy qua
# `pre-bash-guard.sh` (gồm cổng commit) hoặc `pre-edit-guard.sh`. Hook này không có luật chặn riêng.
# Tool chỉ đọc dừng ở bộ lọc dưới đây, trước khi khởi động python (nạp guard.py tốn vài trăm ms). Bộ lọc phải là TẬP CHA
# của các khoá mà `mcp_local.py` hiểu (`tests/test_hook_matchers.py` so hai bên): khớp thừa thì chậm hơn, bỏ sót thì lọt.
# Giới hạn: tool có tên và tham số lạ vẫn lọt; ghi PR/commit ở máy chủ git là việc của `pre-mcp-guard.sh`.
set -uo pipefail

payload="$(cat)"
EXEC_RE='"(command|cmd|commands|command[_-]?line|shell[_-]?command|script)"[[:space:]]*:'
CONTENT_RE='"(contents?|(file[_-]?|new[_-]?|insert[_-]?)?text|data|new[_-]?str(ing)?|new[_-]?source|repl(ace(ment)?)?|patch|diff|code[_-]?edit|edits?|changes|operations)"[[:space:]]*:'
PATH_RE='"((file|notebook|relative|absolute|output)?[_-]?path|path[_-]?in[_-]?project|(target[_-]?)?file|file[_-]?name|uri)"[[:space:]]*:'
NAME_RE='"tool_name"[[:space:]]*:[[:space:]]*"mcp__[^"]*(delete|remove|unlink|rmdir|trash|move|rename|copy)'
ACTION_RE='"(mode|action|operation|op|type)"[[:space:]]*:[[:space:]]*"[^"]*(delete|remove|unlink|rmdir|trash|move|rename|copy)'
shopt -s nocasematch
if ! [[ $payload =~ $EXEC_RE || $payload =~ $NAME_RE || $payload =~ $ACTION_RE ]]; then
  [[ $payload =~ $CONTENT_RE && $payload =~ $PATH_RE ]] || exit 0
fi
shopt -u nocasematch
. "$(dirname "$0")/_lib.sh" || {
  echo "Khung cần xác nhận: thiếu .claude/hooks/_lib.sh nên không xét được tool MCP — chạy lại install.py" >&2
  exit 2
}

# Thiếu python3: không đọc được tham số, theo đúng cách hook Bash xử lý khi thiếu python3 (merge/`gh api` bị chặn).
command -v python3 >/dev/null 2>&1 || exec bash "$(dirname "$0")/pre-bash-guard.sh" <<<"$payload"

done_reading="" note=""
while IFS= read -r -d '' kind && IFS= read -r -d '' item; do
  case "$kind" in
  end)
    done_reading=1
    break
    ;;
  bash) guard="$(dirname "$0")/pre-bash-guard.sh" ;;
  edit) guard="$(dirname "$0")/pre-edit-guard.sh" ;;
  *) fence_closed "Khung cần xác nhận: lời gọi MCP đụng quá nhiều tệp hoặc lệnh để xét từng cái — chia nhỏ rồi gọi lại" ;;
  esac
  out="$(bash "$guard" <<<"$item")" || exit "$?" # exit 2 = cổng commit đỏ, lý do đã ở stderr
  case "$out" in
  *'"permissionDecision": "deny"'* | *'"permissionDecision": "ask"'*)
    printf '%s\n' "$out"
    exit 0
    ;;
  *'"permissionDecision": "allow"'*) ;; # khung không duyệt hộ lời gọi MCP: để luật quyền quyết
  *) note="${out:-$note}" ;;
  esac
done < <(py_run "$(dirname "$0")/mcp_local.py" <<<"$payload" 2>/dev/null)
[ -n "$done_reading" ] || fence_closed "Khung cần xác nhận: không đọc được tham số của tool MCP (mcp_local.py vắng hoặc lỗi) — chạy lại install.py, hoặc dùng tool Bash/Edit"
[ -n "$note" ] && printf '%s\n' "$note"
exit 0
