#!/usr/bin/env bash
# harden_target.sh — reversible hardening of the LAB TARGET ONLY.
#
#   sudo bash scripts/harden_target.sh apply     # snapshot / backup first!
#   sudo bash scripts/harden_target.sh revert
#
# Two profiles are supported and detected automatically:
#   * "standin"       — the Branch B target from scripts/standin_target.sh
#   * "metasploitable"— the approved Metasploitable 2 VM (Debian 5, SysV init)
#
# Everything it touches is copied to a timestamped backup directory first, and
# `revert` restores from it. It is deliberately conservative: it reduces the
# attack surface the assessment reported, it does not attempt to make an
# intentionally vulnerable image "secure" (that is impossible by design).
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODE="${1:-apply}"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="${ROOT}/.standin/logs/hardening_${STAMP}.log"

say() { printf '[harden] %s\n' "$*" | tee -a "${LOG:-/dev/null}"; }
die() { printf '[harden] FATAL: %s\n' "$*" >&2; exit 1; }

detect_profile() {
  if [ -f "$ROOT/.standin/pids" ] || [ -f "$ROOT/.standin/server.py" ]; then echo standin
  elif grep -qi metasploitable /etc/issue 2>/dev/null || [ -d /var/www/dvwa ]; then echo metasploitable
  else echo unknown; fi
}

PROFILE="$(detect_profile)"
[ "$PROFILE" = "unknown" ] && die "unrecognised target. Refusing to change a host that is not the lab target (use --force only if you are certain)."

# ------------------------------------------------------------------ stand-in
standin_apply() {
  local dir="$ROOT/.standin"
  local bak="$dir/hardening-backup-$STAMP"
  mkdir -p "$bak/logs" && cp "$dir/auth.json" "$dir/ftp.json" "$bak/" 2>/dev/null
  say "backup: $bak"

  # 1. remove the hard-coded credential and rotate the token
  python3 - "$dir/auth.json" <<'PY'
import json, secrets, sys, pathlib
p = pathlib.Path(sys.argv[1]); d = json.loads(p.read_text())
d["pass"] = "Rotated-" + secrets.token_hex(8)
d["token"] = secrets.token_hex(16)
p.write_text(json.dumps(d, indent=2))
print("auth.json: password rotated, token rotated (values deliberately not printed)")
PY

  # 2. stop exposing the backup file and make the upload area read-only
  mv "$dir/www/backup/config.php.bak" "$bak/config.php.bak" 2>/dev/null \
    && say "removed /backup/config.php.bak from the web root"
  chmod 555 "$dir/www/upload" 2>/dev/null && say "web upload directory set read-only (555)"
  chmod 555 "$dir/ftproot/upload" 2>/dev/null && say "ftp upload directory set read-only (555)"

  # 3. refuse anonymous FTP and drop write permission
  printf '{"anonymous_enable": false, "write_enable": false}\n' > "$dir/ftp.json"
  say "ftp.json: anonymous access disabled, write disabled"

  # 4. stop leaking a stack trace on /debug
  if grep -q 'traceback.format_exc()' "$dir/server.py" 2>/dev/null; then
    cp "$dir/server.py" "$bak/server.py"
    python3 - "$dir/server.py" <<'PY'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
old = 'return Response("<pre>" + traceback.format_exc() + "</pre>", status=500, mimetype="text/html")'
new = 'return Response("<h1>500 Internal Server Error</h1>", status=500, mimetype="text/html")'
s = p.read_text()
if old in s:
    p.write_text(s.replace(old, new))
    print("server.py: verbose error handler replaced with a generic error page")
else:
    print("server.py: handler pattern not found, left unchanged")
PY
    say "removed the traceback from /debug"
  fi

  # 5. restart with the hardened configuration
  bash "$ROOT/scripts/standin_target.sh" restart | tee -a "$LOG"
  say "applied. retest with: bash scripts/lab.sh retest 127.0.0.1"
}

standin_revert() {
  local bak; bak="$(ls -dt "$ROOT/.standin"/hardening-backup-* 2>/dev/null | head -1)"
  [ -n "$bak" ] || die "no hardening backup found"
  cp "$bak/auth.json" "$bak/ftp.json" "$ROOT/.standin/" 2>/dev/null
  [ -f "$bak/config.php.bak" ] && cp "$bak/config.php.bak" "$ROOT/.standin/www/backup/"
  [ -f "$bak/server.py" ] && cp "$bak/server.py" "$ROOT/.standin/server.py"
  chmod 777 "$ROOT/.standin/www/upload" "$ROOT/.standin/ftproot/upload" 2>/dev/null
  bash "$ROOT/scripts/standin_target.sh" restart
  say "reverted from $bak"
}

# ------------------------------------------------------------ metasploitable
MSF_BAK="/root/hardening-backup-$STAMP"

ms_apply() {
  mkdir -p "$MSF_BAK"
  cp -a /etc/inetd.conf "$MSF_BAK/" 2>/dev/null
  cp -a /etc/vsftpd.conf "$MSF_BAK/" 2>/dev/null
  cp -a /etc/samba/smb.conf "$MSF_BAK/" 2>/dev/null
  iptables-save > "$MSF_BAK/iptables.rules" 2>/dev/null
  say "backup: $MSF_BAK"

  # 1. reduce the inetd attack surface (telnet, rlogin, rsh, rexec, exec)
  if [ -f /etc/inetd.conf ]; then
    sed -i.bak -E 's/^[[:space:]]*(telnet|login|shell|exec|rexec|rlogin|rsh)([[:space:]])/# disabled-by-assessment:\1\2/' /etc/inetd.conf
    say "inetd: telnet/rlogin/rsh/rexec disabled"
  fi

  # 2. FTP: keep the service, remove anonymous access
  if [ -f /etc/vsftpd.conf ]; then
    sed -i.bak -E 's/^[[:space:]]*anonymous_enable=.*/anonymous_enable=NO/' /etc/vsftpd.conf
    say "vsftpd: anonymous_enable=NO"
  fi

  # 3. stop services the assessment showed as unnecessary for a pilot host
  for svc in distcc samba smbd nmbd tomcat6; do
    [ -x "/etc/init.d/$svc" ] && { "/etc/init.d/$svc" stop >/dev/null 2>&1 && say "stopped $svc"; }
  done
  pkill -f distccd 2>/dev/null && say "killed distccd"

  # 4. allow-list the assessor host, drop other inbound traffic
  iptables -F INPUT
  iptables -A INPUT -i lo -j ACCEPT
  iptables -A INPUT -s 192.168.56.102 -j ACCEPT
  iptables -A INPUT -m state --state ESTABLISHED,RELATED -j ACCEPT
  iptables -A INPUT -j DROP
  say "iptables: inbound allow-list = 192.168.56.102 only"

  /etc/init.d/openbsd-inetd restart >/dev/null 2>&1 || /etc/init.d/inetd restart >/dev/null 2>&1
  /etc/init.d/vsftpd restart >/dev/null 2>&1
  say "applied. retest from Kali with: bash scripts/lab.sh retest 192.168.56.101"
}

ms_revert() {
  [ -d "$MSF_BAK" ] || die "no backup at $MSF_BAK"
  cp -a "$MSF_BAK/inetd.conf" /etc/ 2>/dev/null
  cp -a "$MSF_BAK/vsftpd.conf" /etc/ 2>/dev/null
  cp -a "$MSF_BAK/smb.conf" /etc/samba/ 2>/dev/null
  iptables-restore < "$MSF_BAK/iptables.rules" 2>/dev/null
  for svc in distcc samba tomcat6 vsftpd openbsd-inetd; do
    [ -x "/etc/init.d/$svc" ] && "/etc/init.d/$svc" start >/dev/null 2>&1 && say "started $svc"
  done
  say "reverted from $MSF_BAK"
}

# ------------------------------------------------------------------ dispatch
mkdir -p "$ROOT/.standin/logs" 2>/dev/null || LOG="/tmp/hardening_${STAMP}.log"
say "profile=$PROFILE mode=$MODE host=$(hostname 2>/dev/null)"

case "$PROFILE:$MODE" in
  standin:apply)        standin_apply ;;
  standin:revert)       standin_revert ;;
  metasploitable:apply) ms_apply ;;
  metasploitable:revert) ms_revert ;;
  *) die "usage: harden_target.sh apply|revert" ;;
esac

say "record what changed in templates/risk_register.csv (mitigation + retest_status)"
