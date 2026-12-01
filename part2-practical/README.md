# Practical Part (P-P2) — 60-minute delivery kit

Part 2 of the group project is worth **20 values** and is graded in four blocks:

| Criterion (from *Project evaluation criteria*) | Values | What the marker must be able to see |
|---|---|---|
| Implementation | 8 | A real, working lab: Kali + target, host-only network, recorded versions, scoped/prepared, evidence produced by the group |
| Practical tests and comparisons of results | 6 | Several tools actually run on the same target, with outputs **compared** (agreement, disagreement, unique contributions) |
| Prototype validation | 4 | Findings **proven** (PoC), then a mitigation applied and **re-tested** (before/after) |
| Report – Video presentation | 2 | Written practical report + a short recorded demonstration |

Part 1 (the theoretical report in `../Theoretical Report/`) already fixes the method:
six phases from NIST SP 800-115, the evidence fields (Section 4.4), and the risk
heuristic `R = L × I`, `I = max(IC, II, IA)` with bands 1–4 Low, 5–9 Moderate,
10–16 High, 17–25 Critical (Section 5.1). **Part 2 must not invent a new method —
it must execute that one and show the results.**

---

## Read this first: the honest constraint

There is **no VirtualBox, no Kali, no Metasploitable 2, no Nmap** installed on this
machine (checked: `VBoxManage`, `qemu`, `nmap`, `docker`, `msfconsole` all absent).
Provisioning that full chain from zero (VirtualBox kernel extension approval, Kali
ISO ≈ 4 GB, Metasploitable 2 ≈ 800 MB) is not a one-hour job.

So pick a branch **in the first five minutes**:

### Branch A — a teammate already has the VMs running (best case, highest marks)
Metasploitable 2 at `192.168.56.101` + Kali at `192.168.56.102`, both on a VirtualBox
**host-only** adapter. Follow `RUNBOOK.md` → Phase 0–6. Everything is already scripted
in `scripts/lab.sh`; the whole run is ≈ 20 minutes of wall clock and you get the exact
artefacts the rubric asks for (Nmap + NSE + Nikto/Wapiti + Metasploit PoC + retest).

### Branch B — nothing exists yet (deliver a real, smaller lab instead of a fake one)
Do **not** fabricate Metasploitable 2 output. Run `scripts/standin_target.sh` instead.
It plants four weaknesses in a local target on loopback — anonymous FTP with write access
(pyftpdlib on `:2121`), an exposed backup file, a default administrator credential, and a
verbose Flask traceback (`:8081`) — in under a minute, with zero downloads. You then run
the *same* `lab.sh` phases against it and get **genuine** evidence: a real service banner
capture, a real Wapiti scan, findings validated by hand, a real hardening change, and a
real re-test. The report must then say plainly:

> "The image used was a locally built stand-in because the approved Metasploitable 2 VM
> could not be provisioned within the delivery window; the workflow, evidence fields and
> risk model are exactly those of the approved plan."

That sentence costs nothing and keeps the work defensible. Claiming Metasploitable 2
findings you did not produce is misconduct and is trivially detectable (the marker
compares your nmap XML with the known image).

```bash
bash scripts/standin_target.sh start     # provision once, then start (prints the exposure summary)
bash scripts/standin_target.sh status    # are :8081 and :2121 listening?
bash scripts/standin_target.sh restart   # restart without re-planting (see .provisioned)
bash scripts/standin_target.sh stop      # stop both services, keep the files
bash scripts/standin_target.sh reset     # stop, delete .standin/ and re-provision from scratch
```

`reset` is the recovery point on Branch B: after `harden_target.sh` has run, the target
directories are read-only and a plain `rm -rf` fails, so always use `reset`. `start` never
re-plants a removed weakness — that is what makes the retest mean something.

`nmap` is optional on Branch B. It is **not** installed on this machine, and the scripts
record that gap (`evidence/*_retest_nmap_skipped.txt`) rather than inventing a port scan.
`brew install nmap` (≈ 1 minute, binary bottle) closes the gap if you want the full
discovery phase.


---

## The 60 minutes, minute by minute

| Minute | Action | Owner | Output |
|---|---|---|---|
| 0–5 | Choose branch. `bash scripts/lab.sh doctor`. Decide who drives, who writes, who records. | All | Green `doctor` output |
| 5–10 | Start target + snapshot (`VBoxManage snapshot … take pre-test`). Run `lab.sh preflight`. | Driver | `evidence/*preflight*` |
| 10–18 | `lab.sh discover` (ping sweep + full TCP sweep) and `lab.sh scan` (`-sV -sC -O`) | Driver | `*.nmap`, `*.xml` |
| 18–24 | `lab.sh vuln` (NSE `vuln`/`ftp-anon`/`smb-*`) + `lab.sh web` (Nikto and/or Wapiti) | Driver | scanner reports |
| 24–32 | `lab.sh validate` — run the generated Metasploit `.rc` (Branch A) or the curl/FTP PoC (Branch B). Capture the *proof* line (e.g. `id`, file listing). | Driver | PoC transcripts |
| 32–38 | `lab.sh mitigate`, then `lab.sh retest` | Driver | before/after |
| 38–46 | Fill `templates/*.csv` from the evidence files — **only with what you can point at**. Writer starts at minute 10 in parallel. | Writer | 5 CSVs |
| 46–52 | `python3 build_report.py --pdf` → `report_part2.pdf`. Read the warnings it prints. | Writer | PDF |
| 52–57 | `bash scripts/lab.sh collect` → `evidence_bundle_<timestamp>.zip` + `SHA256SUMS_<timestamp>.txt` in the project root; commit and push to the GitHub repo. | Driver | bundle + commit |
| 57–60 | Present from `P-P2_presentation.pptx` (script is in the speaker notes, handout is `slide_script.md`) and record the demo, 3–5 min, using `video_script.md` as the narration. A phone camera on the screen is acceptable and faster. | Presenter | `P-P2_presentation.pptx` + recording |

**Minimum viable submission** if the clock beats you: `report_part2.pdf`, the evidence
bundle, the repo push, and *any* recorded demo. The 2 marks for the video are only lost
if nothing is recorded — a 3-minute phone recording of `nmap` running while you narrate
the risk table is enough.

---

## Who does what (three members, parallel)

- **Driver** — runs `lab.sh`, keeps the target isolated, never edits output.
- **Writer** — watches `evidence/` grow, fills the CSVs, owns `report_part2.md`.
- **Presenter** — owns `video_script.md`, records, and checks the rubric table line by line.

---

## What is in this folder

```
Practical Part/
├── README.md                this file: grading map + 60-minute plan
├── RUNBOOK.md               exact commands, phase by phase, with fallbacks
├── report_part2.md          practical report (prose + table markers)
├── build_report.py          CSVs -> tables -> report_part2_built.md -> PDF
├── md2pdf.py                Markdown -> PDF (Chrome headless; copied from Laboratory 2)
├── video_script.md          3-5 minute demo script and shot list
├── make_slides.py           builds the deck and the handout from the same shot list
├── P-P2_presentation.pptx   9 slides, one per shot; the spoken script is in the notes
├── slide_script.md          slide-by-slide handout: what is on screen, what is said
├── scripts/
│   ├── lab.sh               phased runner: doctor|preflight|discover|scan|vuln|web|validate|mitigate|retest|collect
│   ├── standin_target.sh    Branch B target: start|stop|restart|status|reset (no downloads)
│   └── harden_target.sh     reversible hardening, run on the target, for the retest
├── templates/
│   ├── environment.csv      host/tool versions  (required: Implementation)
│   ├── services.csv         verified service inventory
│   ├── tool_comparison.csv  per-finding agreement between tools (required: comparison)
│   ├── findings.csv         validated / rejected / unresolved findings with PoC + CVSS
│   └── risk_register.csv    R = L x I, band, mitigation, owner, retest
├── msf/                     generated Metasploit resource scripts (review before running)
└── evidence/                every artefact, timestamped, hashed at collect time
```

## Integrity rules that cost nothing and protect the grade

1. Every claim in the report must map to a file in `evidence/`. `lab.sh collect` builds
   the SHA-256 manifest that proves it.
2. A `TBD` in `findings.csv` or `risk_register.csv` is an unfilled placeholder:
   `build_report.py` counts those rows, stamps the build **DRAFT — UNVERIFIED DATA**, and
   exits non-zero. A `CANDIDATE` row is different — it is a finding that was planned and
   deliberately left untested; the builder lists it in `evidence/report_build_status.txt`
   on every build so the gap is visible without pretending the report is unfinished.
3. Only private/loopback targets. `lab.sh` refuses public addresses (Law 109/2009,
   as discussed in Part 1, §4.6).
4. Snapshot before validating; restore after. "Recoverable PoC" is what makes
   *Prototype validation* a controlled test rather than an incident.
