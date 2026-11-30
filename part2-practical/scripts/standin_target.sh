#!/usr/bin/env bash
# standin_target.sh — Branch B fallback target.
#
# A deliberately weak, locally built service on 127.0.0.1 only, so the practical
# workflow (discover -> scan -> compare -> validate -> mitigate -> retest) can be
# executed honestly when the approved Metasploitable 2 VM cannot be provisioned.
# It is NOT Metasploitable 2 and the report must say so.
#
# Weaknesses planted on purpose (each one is validated in Phase 4):
#   1. FTP with anonymous read AND write access          (port 2121)
#   2. Web directory listing exposing a backup file      (port 8081, /backup/config.php.bak)
#   3. Hard-coded administrator credential               (admin/admin -> /admin)
#   4. Verbose error page with a stack trace             (/debug)
#
#   bash scripts/standin_target.sh start|stop|restart|status|logs|reset
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIR="$ROOT/.standin"
WEB_PORT=8081
FTP_PORT=2121

say() { printf '[standin] %s\n' "$*"; }
die() { printf '[standin] FATAL: %s\n' "$*" >&2; exit 1; }

bootstrap() {
  mkdir -p "$DIR/www/upload" "$DIR/www/backup" "$DIR/ftproot/upload" "$DIR/logs"
  # Provision the planted weaknesses exactly once. Re-running start (including the
  # restart inside the hardening script) must not undo a mitigation: a file the
  # hardening removed has to stay removed, or the retest would prove nothing.
  # Start from scratch with: rm -rf .standin && bash scripts/standin_target.sh start
  [ -f "$DIR/.provisioned" ] && return 0
  [ -f "$DIR/ftp.json" ] || printf '{"anonymous_enable": true, "write_enable": true}\n' > "$DIR/ftp.json"
  chmod 777 "$DIR/ftproot/upload"
  [ -f "$DIR/auth.json" ] || cat > "$DIR/auth.json" <<'JSON'
{"user": "admin", "pass": "admin", "token": "s3cr3t-session-token"}
JSON
  [ -f "$DIR/www/index.html" ] || cat > "$DIR/www/index.html" <<'HTML'
<html><head><title>Lucid Jungles Bazaar - pilot status</title></head>
<body><h1>Bazaar pilot status page</h1>
<p>Synthetic content only. No real merchant or citizen data.</p>
<ul><li><a href="/upload/">upload/</a></li><li><a href="/backup/">backup/</a></li></ul>
</body></html>
HTML
  [ -f "$DIR/www/notes.txt" ] || printf 'synthetic merchant listing 1\nsynthetic merchant listing 2\n' > "$DIR/www/notes.txt"
  [ -f "$DIR/www/backup/config.php.bak" ] || cat > "$DIR/www/backup/config.php.bak" <<'PHP'
<?php
// SYNTHETIC BACKUP FILE — planted weakness for the lab, contains no real data
$db_host = "localhost";
$db_user = "bazaar";
$db_pass = "SYNTHETIC-not-a-real-password";
$admin_api_key = "SYNTHETIC-KEY-NOT-REAL";
PHP
  [ -f "$DIR/server.py" ] || cat > "$DIR/server.py" <<'PY'
import json, pathlib, traceback
from flask import Flask, request, Response, abort, make_response

BASE = pathlib.Path(__file__).resolve().parent
WWW = BASE / "www"
AUTH = json.loads((BASE / "auth.json").read_text())
app = Flask(__name__)

def listing(p):
    rows = "".join(f'<li><a href="{c.name}">{c.name}</a></li>' for c in sorted(p.iterdir()))
    return f"<html><body><h1>Index of /{p.name}</h1><ul>{rows}</ul></body></html>"

@app.get("/")
def index():
    return (WWW / "index.html").read_text()

@app.get("/upload/")
@app.get("/backup/")
def autoindex():
    d = WWW / request.path.strip("/")
    if not d.is_dir():
        abort(404)
    return listing(d)

@app.get("/backup/<path:name>")
def backup_file(name):
    f = WWW / "backup" / name
    if not f.is_file():
        abort(404)
    return Response(f.read_text(), mimetype="text/plain")

@app.post("/login")
def login():
    u, p = request.form.get("user", ""), request.form.get("pass", "")
    if u == AUTH["user"] and p == AUTH["pass"]:
        r = make_response({"result": "ok", "role": "administrator",
                           "note": "hard-coded credential accepted"})
        r.set_cookie("session", AUTH["token"])
        return r
    return Response("login failed", status=401)

@app.get("/admin")
def admin():
    if request.cookies.get("session") != AUTH["token"]:
        return Response("authentication required", status=401)
    return {"flag": "SYNTHETIC-ADMIN-AREA",
            "message": "administrator functions reachable with the default credential"}

@app.get("/debug")
def debug_page():
    raise RuntimeError("synthetic failure: connection string exposed in traceback")

@app.errorhandler(Exception)
def verbose_error(e):
    return Response("<pre>" + traceback.format_exc() + "</pre>", status=500, mimetype="text/html")

app.run(host="127.0.0.1", port=8081, debug=False)
PY
  [ -f "$DIR/ftp_server.py" ] || cat > "$DIR/ftp_server.py" <<'PY'
import json, pathlib
from pyftpdlib.authorizers import DummyAuthorizer
from pyftpdlib.handlers import FTPHandler
from pyftpdlib.servers import FTPServer

base = pathlib.Path(__file__).resolve().parent
cfg = json.loads((base / "ftp.json").read_text()) if (base / "ftp.json").exists() else {}
anon = cfg.get("anonymous_enable", True)
perm = "elradfmwMT" if cfg.get("write_enable", True) else "elr"

a = DummyAuthorizer()
if anon:
    a.add_anonymous(str(base / "ftproot"), perm=perm)
a.add_user("ftpuser", "ftpuser", str(base / "ftproot"), perm=perm)
h = FTPHandler
h.authorizer = a
h.passive_ports = range(60000, 60050)
FTPServer(("127.0.0.1", 2121), h).serve_forever()
PY
  : > "$DIR/.provisioned"
}

port_open() {
  python3 - "$1" <<'PY'
import socket, sys
s = socket.socket()
s.settimeout(2)
sys.exit(0 if s.connect_ex(("127.0.0.1", int(sys.argv[1]))) == 0 else 1)
PY
}

start_one() {
  # exec so that $! is the python pid (not a lingering subshell) and the child
  # never inherits the caller's stdout — otherwise a shell pipeline blocks forever
  local name="$1" py="$2"
  ( cd "$DIR" && exec python3 "$py" ) </dev/null >"$DIR/logs/$name.log" 2>&1 &
  echo "$!" > "$DIR/$name.pid"
}

health() {
  if curl -sS --max-time 3 "http://127.0.0.1:$WEB_PORT/" >/dev/null 2>&1; then
    say "web  ok  http://127.0.0.1:$WEB_PORT/  (pid $(cat "$DIR/web.pid" 2>/dev/null || echo '?'))"
  else
    say "web  FAILED — see $DIR/logs/web.log"; tail -5 "$DIR/logs/web.log" 2>/dev/null
  fi
  # The FTP health check must not depend on anonymous login: after hardening that
  # login is expected to fail, and a failing login is not a failing service.
  if grep -q '"anonymous_enable": true' "$DIR/ftp.json" 2>/dev/null; then
    if curl -sS --max-time 3 "ftp://127.0.0.1:$FTP_PORT/" >/dev/null 2>&1; then
      say "ftp  ok  anonymous login accepted  (pid $(cat "$DIR/ftp.pid" 2>/dev/null || echo '?'))"
    else
      say "ftp  FAILED — see $DIR/logs/ftp.log"; tail -5 "$DIR/logs/ftp.log" 2>/dev/null
    fi
  else
    if port_open "$FTP_PORT"; then
      say "ftp  listening, anonymous access disabled by configuration  (pid $(cat "$DIR/ftp.pid" 2>/dev/null || echo '?'))"
    else
      say "ftp  FAILED — see $DIR/logs/ftp.log"; tail -5 "$DIR/logs/ftp.log" 2>/dev/null
    fi
  fi
  printf '[standin] exposure: ftp-anon=%s backup-file=%s admin-admin=%s debug-traceback=%s\n' \
    "$(grep -q '"anonymous_enable": true' "$DIR/ftp.json" && echo yes || echo no)" \
    "$([ -f "$DIR/www/backup/config.php.bak" ] && echo yes || echo no)" \
    "$(grep -q '"pass": *"admin"' "$DIR/auth.json" && echo yes || echo no)" \
    "$(grep -q 'traceback.format_exc()' "$DIR/server.py" && echo yes || echo no)"
}

start() {
  bootstrap
  start_one web server.py
  start_one ftp ftp_server.py
  sleep 2
  printf 'web %s\nftp %s\nweb_port %s\nftp_port %s\n' \
    "$(cat "$DIR/web.pid")" "$(cat "$DIR/ftp.pid")" "$WEB_PORT" "$FTP_PORT" > "$DIR/pids"
  health
}

free_port() {
  # A pidfile can go stale (crash, deleted directory, earlier kill). Release the
  # port only when the listener is one of our two python files.
  local port="$1" pids pid cmd
  pids="$(lsof -nP -iTCP:"$port" -sTCP:LISTEN -t 2>/dev/null || true)"
  for pid in $pids; do
    cmd="$(ps -p "$pid" -o command= 2>/dev/null || true)"
    case "$cmd" in
      *server.py*|*ftp_server.py*) kill "$pid" 2>/dev/null && say "released port $port (stale pid $pid)";;
      *) warn "port $port is held by an unrelated process: $cmd";;
    esac
  done
}

stop() {
  for p in web ftp; do
    if [ -f "$DIR/$p.pid" ]; then kill "$(cat "$DIR/$p.pid")" 2>/dev/null && say "stopped $p"; fi
    rm -f "$DIR/$p.pid"
  done
  rm -f "$DIR/pids"
  sleep 1
  free_port "$WEB_PORT"
  free_port "$FTP_PORT"
}

case "${1:-start}" in
  start)   start ;;
  stop)    stop ;;
  restart) stop; sleep 1; start ;;
  reset)
    # a hardened target has read-only directories, so a plain rm -rf fails:
    # restore owner write permission first, then rebuild the planted target
    stop
    chmod -R u+w "$DIR" 2>/dev/null
    rm -rf "$DIR"
    say "removed $DIR — provisioning a fresh planted target"
    start ;;
  status)
    if [ -f "$DIR/pids" ]; then
      web_pid=""; ftp_pid=""; web_port=""; ftp_port=""
      while read -r key value; do
        case "$key" in
          web)      web_pid="$value" ;;
          ftp)      ftp_pid="$value" ;;
          web_port) web_port="$value" ;;
          ftp_port) ftp_port="$value" ;;
        esac
      done < "$DIR/pids"
      say "pid web=${web_pid:-?} ftp=${ftp_pid:-?}  ports web=${web_port:-?} ftp=${ftp_port:-?}"
      health
    else say "not running (start it with: bash scripts/standin_target.sh start)"; fi ;;
  logs)    tail -n 40 "$DIR"/logs/*.log 2>/dev/null || say "no logs yet" ;;
  *) die "usage: standin_target.sh start|stop|restart|status|logs|reset" ;;
esac
