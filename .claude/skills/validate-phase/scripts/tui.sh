#!/usr/bin/env bash
# Drive a terminal app in a private tmux server for /validate-phase runs.
#
# Every command uses its own tmux server (socket "mcval", or $MCVAL_SOCKET) started without the
# user's ~/.tmux.conf, so the runs never touch the user's own tmux sessions and do not depend on
# their tmux settings. Panes stay open after the app exits (remain-on-exit), so a crash and its
# traceback can still be captured.
#
#   tui.sh start  SESSION W H 'COMMAND'   start COMMAND in a detached WxH session, wait for output
#   tui.sh key    SESSION KEY...          send tmux key names one by one (Enter, Escape, BSpace,
#                                         Down, Tab, F7, C-h, M-r, +), waiting after each
#   tui.sh text   SESSION 'TEXT'          type TEXT literally, then wait
#   tui.sh cap    SESSION                 screen as plain text
#   tui.sh capc   SESSION                 screen with colour codes (24-bit SGR), for cells.py
#   tui.sh wait   SESSION REGEX [SEC]     wait until the screen matches REGEX (default 10 s)
#   tui.sh settle SESSION                 wait until the screen stops changing
#   tui.sh resize SESSION W H             resize the window, then wait
#   tui.sh dead   SESSION                 print "alive", or "dead <exit status>" if the app exited
#   tui.sh extkeys on|off                 forward modified keys (C-Enter) as distinct key codes
#   tui.sh attach-cmd SESSION             print the command a person runs to watch the session
#   tui.sh stop   SESSION                 kill one session
#   tui.sh stop-all                       kill the private tmux server (only this script's sessions)
set -euo pipefail

SOCKET="${MCVAL_SOCKET:-mcval}"
TM=(tmux -L "$SOCKET" -f /dev/null)

usage() { sed -n '2,23p' "$0" >&2; exit 2; }

# Wait until two captures 0.25 s apart are equal (at most about 4 s), after a short first pause
# so the app has started reacting to the last key.
settle() {
  local s=$1 prev cur i
  sleep 0.3
  prev=$("${TM[@]}" capture-pane -t "$s" -p -e 2>/dev/null || true)
  for i in $(seq 1 15); do
    sleep 0.25
    cur=$("${TM[@]}" capture-pane -t "$s" -p -e 2>/dev/null || true)
    [ "$cur" = "$prev" ] && return 0
    prev=$cur
  done
  return 0
}

cmd=${1:-}; [ -n "$cmd" ] || usage; shift

case "$cmd" in
  start)
    [ $# -ge 4 ] || usage
    s=$1 w=$2 h=$3; shift 3
    "${TM[@]}" new-session -d -s "$s" -x "$w" -y "$h" "$*" \; set-option -t "$s" remain-on-exit on
    for i in $(seq 1 80); do  # up to 20 s for the first non-blank screen
      sleep 0.25
      if "${TM[@]}" capture-pane -t "$s" -p | grep -q '[^[:space:]]'; then break; fi
    done
    settle "$s"
    ;;
  key)
    [ $# -ge 2 ] || usage
    s=$1; shift
    for k in "$@"; do "${TM[@]}" send-keys -t "$s" "$k"; settle "$s"; done
    ;;
  text)
    [ $# -eq 2 ] || usage
    "${TM[@]}" send-keys -t "$1" -l "$2"; settle "$1"
    ;;
  cap)
    [ $# -eq 1 ] || usage
    "${TM[@]}" capture-pane -t "$1" -p
    ;;
  capc)
    [ $# -eq 1 ] || usage
    "${TM[@]}" capture-pane -t "$1" -p -e
    ;;
  wait)
    [ $# -ge 2 ] || usage
    s=$1 re=$2 t=${3:-10}
    n=$(( t * 4 ))
    for i in $(seq 1 "$n"); do
      if "${TM[@]}" capture-pane -t "$s" -p | grep -Eq -- "$re"; then exit 0; fi
      sleep 0.25
    done
    echo "timeout: /$re/ not on screen after ${t}s" >&2; exit 1
    ;;
  settle)
    [ $# -eq 1 ] || usage
    settle "$1"
    ;;
  resize)
    [ $# -eq 3 ] || usage
    "${TM[@]}" set-option -t "$1" window-size manual
    "${TM[@]}" resize-window -t "$1" -x "$2" -y "$3"; settle "$1"
    ;;
  dead)
    [ $# -eq 1 ] || usage
    out=$("${TM[@]}" display-message -t "$1" -p '#{pane_dead} #{pane_dead_status}')
    case "$out" in 1*) echo "dead ${out#1 }";; *) echo alive;; esac
    ;;
  extkeys)
    [ $# -eq 1 ] || usage
    case "$1" in on) v=always;; off) v=off;; *) usage;; esac
    "${TM[@]}" set-option -s extended-keys "$v"
    ;;
  attach-cmd)
    [ $# -eq 1 ] || usage
    echo "tmux -L $SOCKET attach -t $1"
    ;;
  stop)
    [ $# -eq 1 ] || usage
    "${TM[@]}" kill-session -t "$1" 2>/dev/null || true
    ;;
  stop-all)
    "${TM[@]}" kill-server 2>/dev/null || true
    ;;
  *) usage ;;
esac
