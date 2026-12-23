#!/usr/bin/env bash
# fence.sh — hook guard làm gì khi KHÔNG xét được bằng guard.py (ADR-0185): thiếu `python3`, `python3` quá cũ hay là tệp giả,
# `_lib.sh`/`guard.py` vắng hoặc hỏng, guard ném lỗi lúc xét. Chỉ được nạp lúc đó nên hook lành không tốn thêm gì.
# Bash thuần, không gọi chương trình ngoài và không dựa vào `_lib.sh`: thứ đang hỏng có thể chính là chúng.
# Không biết guard lành sẽ nói gì thì chặn, ở mọi chính sách. Cho qua chỉ hai nhóm nhận ra được chắc chắn: lệnh chỉ đọc và
# lệnh hay lần sửa để khôi phục hàng rào. Mọi kết luận đều kèm lời báo tới được agent.

payload="${payload-}" # stdin của hook, do hook đọc trước khi nạp tệp này
# Chữ của một từ thường: không nháy, glob, biến, ngoặc, dấu nối lệnh hay khoảng trắng nên shell không đổi nghĩa nó.
FENCE_WORD='[A-Za-z0-9_./=,@+:^~%-]+'
FENCE_FILE='\.claude/hooks/[A-Za-z0-9_-]+\.(py|sh)'
FENCE_READ_RE="^(git +(status|diff|log|show|rev-parse)( +$FENCE_WORD)*|git +branch +--show-current|pwd|(command +-v|which) +[a-z0-9_.-]+|python3 +(--version|-V)|ls( +$FENCE_WORD)*|cat( +(\./)?$FENCE_FILE)+)\$"
FENCE_REPAIR_RE="^(git +(checkout( +HEAD)? +--|restore) +(\./)?$FENCE_FILE|python3 +(([A-Za-z0-9_./~]$FENCE_WORD|[.~A-Za-z0-9_])/)?scripts/install\.py( +$FENCE_WORD)*)\$"
FENCE_UNARM_RE='^gh +pr +merge +[0-9]+ +--disable-auto$' # máy luôn tắt được auto-merge (LOOP-STOP-005)
# Tool MCP mà hộp thoại quyền không được mở khi guard hỏng; tool chỉ đọc vẫn để người trả lời.
FENCE_MCP_RE='"tool_name"[[:space:]]*:[[:space:]]*"mcp__[^"]*(merge|create|update|push|write|edit|delete|move|comment|fork|trigger|enable|exec|run|shell)'

fence_field() { # $1=khoá → FENCE_VALUE; 1 khi vắng, lặp, không phải chuỗi, hay giá trị có `\`
  local key="\"$1\"" re="\"$1\"[[:space:]]*:[[:space:]]*\"([^\"\\\\]*)\"" rest
  FENCE_VALUE=""
  [[ $payload =~ $re ]] || return 1
  FENCE_VALUE="${BASH_REMATCH[1]}"
  rest="${payload#*"$key"}"
  [[ $rest != *"$key"* ]]
}

fence_command() { # 0 = lệnh trong payload nhận ra được là chỉ đọc hoặc khôi phục
  fence_field command || return 1
  local cmd="$FENCE_VALUE"
  cmd="${cmd#"${cmd%%[! ]*}"}"
  cmd="${cmd%"${cmd##*[! ]}"}"
  case "$cmd" in
  *--out*) return 1 ;; # `git diff --output=f` ghi tệp
  ls*:*) return 1 ;;   # PowerShell: `ls env:` in biến môi trường
  esac
  [[ $cmd =~ $FENCE_UNARM_RE ]] && FENCE_STRICT_ASKS=1 && return 0
  [[ $cmd =~ $FENCE_READ_RE || $cmd =~ $FENCE_REPAIR_RE ]]
}

fence_edit() { # 0 = sửa đúng một tệp hook của khung trong dự án này
  fence_field file_path || return 1
  local root="${CLAUDE_PROJECT_DIR:-}" path="$FENCE_VALUE" re="^/$FENCE_FILE\$"
  root="${root%/}"
  [[ -n $root && $path == "$root"/* && ${path#"$root"} =~ $re && ! -L $path && ! -L $root/.claude && ! -L $root/.claude/hooks ]] ||
    return 1
  FENCE_STRICT_ASKS=1
}

fence_permission() { # như trên, chế độ suy từ `tool_name`
  [[ $payload =~ \"tool_name\"[[:space:]]*:[[:space:]]*\"mcp__ ]] && { ! [[ $payload =~ $FENCE_MCP_RE ]] || [[ $payload =~ disable_pr_auto ]]; } &&
    return 0
  fence_command || fence_edit
}

fence_json() { # $1=chữ → FENCE_VALUE: chuỗi JSON có nháy
  local s="$1"
  s="${s//\\/\\\\}"
  s="${s//\"/\\\"}"
  FENCE_VALUE="\"${s//$'\n'/\\n}\""
}

fence_print() { # $1=deny|ask|pass $2=lý do; in JSON của hook, luôn exit 0
  local why
  fence_json "$2"
  why="$FENCE_VALUE"
  if [ "$FENCE_MODE" = permission ]; then
    [ "$1" = deny ] &&
      printf '%s\n' '{"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "deny", "message": '"$why"'}}}'
  elif [ "$1" = pass ]; then
    printf '%s\n' '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": '"$why"'}}'
  else
    printf '%s\n' '{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "'"$1"'", "permissionDecisionReason": '"$why"'}}'
  fi
  exit 0
}

# Hàng rào hỏng: quyết định rồi exit 0. `payload` là stdin của hook. Chính sách lạ cũng là `strict` (như `_lib.sh`).
fence_down() { # $1=bash|edit|mcp|tool|permission $2=python|guard|rules|lib, hoặc câu nêu chỗ hỏng và cách sửa
  local LC_ALL=C FENCE_MODE="$1" FENCE_STRICT_ASKS="" FENCE_VALUE="" why="$2"
  case "$2" in
  python) why="máy không có python3; người dùng cài CPython 3.13 trở lên vào PATH rồi mở lại phiên" ;;
  guard) why=".claude/hooks/guard.py vắng, rỗng hoặc không nạp được (tệp hỏng, hoặc python3 không phải CPython 3.13 trở lên); khôi phục bằng git checkout -- .claude/hooks/guard.py, bằng install.py, hoặc sửa bằng Edit" ;;
  rules) why="guard.py ném lỗi lúc đọc; viết lại thành lệnh đơn giản hơn, còn lỗi thì khôi phục hoặc sửa .claude/hooks/guard.py" ;;
  lib) why=".claude/hooks/_lib.sh vắng hoặc hỏng; khôi phục bằng git checkout -- .claude/hooks/_lib.sh hoặc install.py" ;;
  esac
  why="Hàng rào của khung không xét được lời gọi này: $why."
  [ -n "${XG_WARN:-}" ] && why="$XG_WARN
$why"
  if "fence_$1"; then
    case "${XT_GUARD_POLICY:-}" in
    "" | default) ;;
    *) [ -n "$FENCE_STRICT_ASKS" ] && fence_print ask "$why Chính sách strict: người xác nhận lời gọi này." ;;
    esac
    fence_print pass "$why Lời gọi này chỉ đọc hoặc khôi phục hàng rào nên vẫn chạy; sửa xong rồi mới làm việc khác."
  fi
  fence_print deny "$why Chỉ còn chạy lệnh chỉ đọc đơn giản (git status, ls…) và lệnh khôi phục hàng rào; đọc tệp bằng tool Read hoặc Grep."
}
fence_bash() { fence_command; }
fence_mcp() { return 1; } # tool tắt auto-merge đã qua trước khi tới đây
fence_tool() { # tool MCP chạy lệnh: chỉ khi `command` là tham số duy nhất (`args`, `script` đi kèm đổi nghĩa lệnh)
  local re='"tool_input"[[:space:]]*:[[:space:]]*\{[[:space:]]*"command"[[:space:]]*:[[:space:]]*"[^"]*"[[:space:]]*\}'
  [[ $payload =~ $re ]] && fence_command
}
