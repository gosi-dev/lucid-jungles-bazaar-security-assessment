# RUNBOOK — executing the Part 1 method in the lab

Target of this document: turn the approved plan (§4 of the theoretical report) into
evidence, fast, without stepping outside the authorised boundary.

Conventions used throughout:

- `TARGET` — the vulnerable host. Branch A: `192.168.56.101` (Metasploitable 2).
  Branch B: `127.0.0.1` (stand-in).
- `KALI` — the assessment host. Branch A: `192.168.56.102`. Branch B: this Mac.
- Every phase writes to `evidence/<UTC timestamp>_<phase>.<ext>` and prints the path.
- Nothing is deleted. Failed scans are evidence too.

---

## Phase 0 — authorise, prepare, baseline (NIST 800-115: planning)

Branch A, on the **host** (not inside a VM):

```bash
VBoxManage list hostonlyifs                      # confirm the host-only adapter exists
VBoxManage snapshot "Metasploitable2" take "pre-test-$(date +%Y%m%d-%H%M)"   # recovery point
VBoxManage showvminfo "Metasploitable2" | grep -E 'NIC|memory|State'
```

Confirm in VirtualBox that the target has **only** the host-only adapter enabled —
no NAT, no bridged adapter. This is the trust boundary drawn in Figure 1 of the
theoretical report; if you cannot confirm it, stop (Part 1, §4.1 and §4.6).

Branch B:

```bash
bash scripts/standin_target.sh start    # provision once + start (prints the exposure summary)
bash scripts/standin_target.sh status   # confirms :8081 and :2121 answer
bash scripts/lab.sh doctor              # tool presence; on this machine it says "ready for Branch B"
```

Subcommands: `start` (provision if needed, then run), `stop`, `restart` (never re-plants a
weakness that hardening removed), `status`, and `reset` (stop, delete `.standin/`, provision
again — the recovery point once hardening has left the tree read-only).

`nmap` is optional here. It is absent on this machine, so `discover`/`scan` cannot run and
the retest records `*_retest_nmap_skipped.txt` instead of a fabricated sweep. The
application-level phases (`web`, `validate`, `mitigate`, `retest`) work without it.

On either branch:

```bash
bash scripts/lab.sh doctor          # tool presence and the branch it permits
bash scripts/lab.sh preflight       # versions, date, IPs, route -> evidence/
```

`preflight` is what feeds `templates/environment.csv`. The rubric's *Implementation*
marks are largely decided here: a marker wants concrete versions, an IP plan, and a
snapshot, not a screenshot of a desktop.

---

## Phase 1 — discover (service inventory)

```bash
bash scripts/lab.sh discover $TARGET
```

Runs, in order, and keeps each artefact:

| Step | Command (inside the script) | Why |
|---|---|---|
| ping sweep | `nmap -sn -n 192.168.56.0/24` | proves which hosts are up on the segment |
| fast sweep | `nmap -n -Pn --top-ports 1000 -T4 $TARGET` | quick picture, reviewable in seconds |
| full TCP | `nmap -n -Pn -p- --min-rate 2000 -T4 $TARGET` | nothing assumed; the report needs "all 65535 tested" |
| UDP (top 50) | `nmap -n -Pn -sU --top-ports 50 $TARGET` | optional, slower; skip if the clock is tight |

Fill `templates/services.csv` **only** from these files (port, protocol, service,
version, evidence file, timestamp). On Metasploitable 2 expect the Rapid7 example
inventory (ftp, ssh, telnet, smtp, http, rpc, netbios-ssn, mysql, postgresql,
vnc, X11, tomcat, ajp13, …) — but write down what *your* scan returned, not what the
guide says (Part 1, §2.2 makes exactly this point).

---

## Phase 2 — version/script scan and analysis

```bash
bash scripts/lab.sh scan $TARGET
```

`nmap -sV -sC -O --version-all -p <ports from phase 1>` plus `--script=banner`.
This is what converts "port 21 open" into "vsftpd 2.3.4", which is the observation the
risk model can act on. Record the exact command line in the report — reproducibility is
part of *Implementation*.

---

## Phase 3 — vulnerability / web scanning (the "comparison" material)

```bash
bash scripts/lab.sh vuln $TARGET            # NSE: vuln, ftp-anon, smb-enum-shares, smb-vuln-*, http-*
bash scripts/lab.sh web  $TARGET            # Nikto and/or Wapiti against http://$TARGET/
bash scripts/lab.sh web  127.0.0.1 8081     # Branch B: non-standard port (default is 80)
```

`web` takes an optional port so the stand-in does not have to run on 80. Branch B has no
Nikto, so the script falls back to Wapiti (`~/.local/bin/wapiti` or
`~/Library/Python/*/bin/wapiti`, version 3.1.8 here), and `doctor` reports whether it was
found. Wapiti's run log on this host carries `Unable to find a module named ssl` — first
`No module named 'humanize'`, and after that is installed, `No module named 'sslyze'`. The
`ssl` module only inspects TLS, so it does not explain a miss on plain HTTP, but the scan is
still literally partial: record it that way, or `python3 -m pip install --user humanize
sslyze` before the run. Branch B also has no `nmap`,
so no NSE step happened: record that in
`tool_comparison.csv` as `not run` rather than leaving a blank that looks like a clean scan.

The point of this phase is **not** a longer list of alerts. It is material for
`templates/tool_comparison.csv`: for each candidate finding, which tool reported it
(Nmap NSE / Nikto / Wapiti / manual review), and where they disagree. That table is the
6-value *Practical tests and comparisons of results* criterion, and it is the empirical
counterpart of the Part 1 literature (scanner output varies: Alsaleh et al., 2017;
Alazmi & Conte de Leon, 2022; Abdulghaffar et al., 2023).


---

## Phase 4 — validation (prototype validation, 4 values)

Rule from Part 1 §4.3: *a scanner alert is a candidate until it has been checked.*

Branch A — Metasploit resource scripts are generated for you:

```bash
bash scripts/lab.sh validate $TARGET        # writes msf/*.rc and prints the exact command
msfconsole -q -r msf/01_vsftpd_234_backdoor.rc
```

`lab.sh` deliberately does **not** fire exploits by itself: you read the `.rc`, confirm
the module, the payload and `RHOSTS`, then run it. Capture the returned shell prompt
(`id`, `hostname -I`) as the proof. Then restore the snapshot to the pre-test state
before the next module.

Branch B — manual, no exploit framework needed:

```bash
curl -s ftp://127.0.0.1:2121/                                    # anonymous listing
printf 'poc-%s\n' "$(date -u +%FT%TZ)" > /tmp/poc.txt
curl -s -T /tmp/poc.txt ftp://127.0.0.1:2121/upload/poc.txt      # proves write access
curl -s http://127.0.0.1:8081/                                   # directory listing of the web root
```

A write into a directory that should be read-only is a validated finding with real
impact — integrity, not just disclosure. That is enough to satisfy this criterion
honestly.

For every validated item, set `status=Confirmed` in `findings.csv`, add the evidence
file, and record the minimum PoC needed to reproduce it.

---

## Phase 5 — mitigate and re-test (closes the loop)

```bash
# Branch A: copy the hardening script into the VM and run it there
scp scripts/harden_target.sh msfadmin@$TARGET:/tmp/
ssh msfadmin@$TARGET 'sudo bash /tmp/harden_target.sh apply'

# Branch B: run locally
sudo bash scripts/harden_target.sh apply        # it detects the stand-in services
```

`harden_target.sh` backs everything up first (`/root/hardening-backup-<ts>/`), then:

- disables unnecessary services (telnet/rlogin/rsh/rexec, distcc, vsftpd or its
  anonymous access, unused Samba shares);
- adds an iptables allow-list so only the assessor host reaches the remaining ports;
- for the stand-in: `anonymous_enable=NO`, read-only web root, credential endpoint removed.

Then:

```bash
bash scripts/lab.sh retest $TARGET      # same phases, new timestamps
```

The retest output is the **before/after** evidence. In `risk_register.csv` set
`retest_status` to `Mitigated`, `Partially mitigated` or `Open`, and explain *why* —
"port still open but anonymous access refused" is a partial mitigation, not a win.

Rollback at any time:

```bash
sudo bash scripts/harden_target.sh revert
```

---

## Phase 6 — collect, report, submit

```bash
bash scripts/lab.sh collect            # evidence_bundle_<stamp>.zip + SHA256SUMS_<stamp>.txt
python3 build_report.py --pdf          # -> report_part2_built.md + report_part2.pdf
```

Check the bundle before submitting — two independent verifications, because they answer
different questions:

```bash
stamp=$(ls -1 SHA256SUMS_*.txt | tail -1 | sed 's/SHA256SUMS_//; s/\.txt//')
shasum -a 256 -c "SHA256SUMS_$stamp.txt"                 # live tree + the zip itself
mkdir -p /tmp/verify && unzip -q "evidence_bundle_$stamp.zip" -d /tmp/verify
( cd /tmp/verify && shasum -a 256 -c SHA256SUMS.txt )    # the copy inside the bundle
```

`shasum -a 256 -c` is the macOS spelling; Linux uses `sha256sum -c`. Both manifests exclude
themselves, since a file cannot contain its own hash; the root manifest is the per-file list
(the CSV paths point at `templates/`, where they live in the project tree) plus one extra
line for the zip. Nothing is redacted, so the two runs must report the same
hashes — if they disagree, the bundle was not built from this tree.

Then, in the repository clone (`../Theoretical Report GitHub Copy/`):

```bash
git add -A && git commit -m "Add practical part: evidence, report and demo script"
git push origin main
```

Keep the evidence off the public internet: the repo is private, and every credential in it
is synthetic — `SYNTHETIC-not-a-real-password`, `admin/admin` on a loopback-only service.
They are deliberately readable so a marker can check the method end to end; nothing in the
bundle is a real secret. Screenshots that show passwords must be redacted before they go
into the PDF (Part 1, §4.4).

---

## If something breaks (decide in under 2 minutes, then move on)

| Symptom | Fix |
|---|---|
| Target unreachable | `VBoxManage list runningvms`; check the host-only adapter is `192.168.56.1/24`; ping the target; if it sits on NAT, switch the adapter — never bridge |
| `nmap -p-` too slow | drop to `--min-rate 5000`, or scan `1-10000` and say so in the report |
| NSE `vuln` script hangs > 3 min | Ctrl-C, keep the partial output (it is still evidence), move to `web` |
| Metasploit module fails | that is a **rejected** finding — record `status=Unresolved` with the error; a rejected candidate is a legitimate comparison result |
| No time for the video | record 3 minutes on a phone now; a rough recording beats a missing one |

Every one of these belongs in the report's *Limitations* section. Markers reward
accurate accounts of failed attempts far more than a suspiciously perfect run.

Optional, if a scanner VM is already available: an OpenVAS/Greenbone run gives a
third independent column and makes the comparison much stronger. Do not install it now.
