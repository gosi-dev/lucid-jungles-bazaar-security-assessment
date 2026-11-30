# Network Vulnerability Assessment and Penetration Testing in a Digital-City Bazaar Pilot
## Part 2 — Practical assessment: implementation, results and validation

| | |
|---|---|
| **Course** | Security in Networks and Information Systems (SRSI) |
| **Master** | Computer Engineering (B104), ISCTE – Instituto Universitário de Lisboa |
| **Group** | Godson Okpako Osifihor (143771), Nonso Ekwueme (133765), Chukwuemeka Christian Ogbonna (140517) |
| **Instructor** | José André Moura |
| **Deliverable** | Part 2 (P-P2) — Practice, 20 values |
| **Companion document** | Part 1, *Theoretical Report* (`../Theoretical Report/report.pdf`) |
| **Test dates** | 30 November 2026 (UTC timestamps in `evidence/*_preflight.txt`) |
| **Repository** | https://github.com/gosi-dev/lucid-jungles-bazaar-security-assessment |

**Abstract.** This document reports the practical execution of the assessment method
specified in Part 1. The method treats one deliberately vulnerable host as a legacy
service in the hypothetical Bazaar district of Lucid Jungles and follows the six phases
of NIST SP 800-115: authorise and prepare, discover, analyse, validate, prioritise, and
report with retest. The report records the implemented lab, the tool versions and
settings, the verified service inventory, a comparison of what the available checking
paths did and did not detect, the controlled proof of concept used for each finding, the
contextual risk rating derived from the project heuristic `R = L × I`, the mitigations
applied, and the before-and-after evidence from the retest. Limitations are stated
explicitly, including what a single training host cannot establish about a city-scale
service environment.

**Keywords:** vulnerability assessment; penetration testing; evidence; scanner comparison; risk prioritisation; retest

> **Note on data.** Tables are generated from `templates/*.csv` by `build_report.py`.
> A cell reading `TBD` is an unfilled placeholder and stamps the build as a draft until it
> is replaced with an observation that can be pointed at in `evidence/`. A row whose status
> is `CANDIDATE` is not a placeholder: it is a finding that was planned for the vulnerable
> image and deliberately left untested because that image was not available. Those rows are
> listed in `evidence/report_build_status.txt` on every build so the gap stays visible.

---

# 1. Purpose, scope and authorisation

## 1.1 What this part adds to Part 1

Part 1 designed the assessment and deliberately reported no results. Part 2 supplies
them: the assembled environment, the executed tests, the evidence, the validated
findings, the comparative analysis between tools, the risk register, the mitigation,
and the retest. The research questions of Part 1 are answered here in empirical terms:

1. *Which repeatable activities discover and validate weaknesses in the isolated pilot?*
   — Section 3 reports what each activity actually produced, and where each was silent.
2. *How can limited evidence become prioritised, context-aware recommendations?*
   — Sections 5 and 6 apply the Part 1 heuristic and record what changed afterwards.

Nothing in this document re-opens the method. Where practice forced a deviation
(a tool unavailable, a script timing out, an exploit that failed), the deviation is
recorded in the relevant section and in Section 7, because a documented deviation is
evidence and an undocumented one is a defect.

## 1.2 Authorisation and rules of engagement

| Item | Decision recorded for this phase |
|---|---|
| Authority | Course group project, instructor-approved proposal (Part 1, `groupproject2026`) |
| Target | the assigned vulnerable host (Metasploitable 2) where it could be provisioned; otherwise only the local stand-in built for this phase (Section 2.1). No other address was contacted |
| Network boundary | VirtualBox host-only segment, or loopback for the locally built stand-in |
| Excluded | public/university networks, any Lucid Jungles or municipal system, denial of service, persistence, traffic outside the segment |
| Data | synthetic only; no genuine merchant, citizen or payment record was created or exposed |
| Recovery | documented recovery point taken before validation: VirtualBox snapshot (Branch A), or `standin_target.sh reset` + `harden_target.sh revert` (Branch B); restoration verified afterwards |
| Stop condition | target identity or isolation uncertain, or unexpected disruption observed |
| Legal basis | Law No. 109/2009 on computer crime, as discussed in Part 1 §4.6; permission and a narrow scope are prerequisites |

The target was never bridged to a production network. In the VirtualBox profile the NAT
and bridged adapters were left disabled for the target VM, so the only reachable path was
the host-only adapter. On the branch that actually ran, that boundary is narrower still:
the only reachable path is the loopback interface, and the target exists only as long as
`.standin/` does.

---

# 2. Implementation

## 2.1 Architecture and addressing

| Element | Address | Role |
|---|---|---|
| Assessment host (macOS 15.7.4, this laptop) | `127.0.0.1`, no external interface used | runs the checks in Appendix B |
| Target host (locally built stand-in, Branch B) | `127.0.0.1:8081` (HTTP), `127.0.0.1:2121` (FTP) | the only system in scope |
| Segment | loopback only; no VirtualBox adapter, no route off-host | trust boundary; nothing leaves the machine |
| Recovery point | `scripts/standin_target.sh reset` (rebuilds the planted target) and `harden_target.sh --revert` (restores pre-hardening files) | allows the target to be restored after each proof of concept |

The implementation used the phased runner `scripts/lab.sh`, which writes every command
line, its output and its exit status into `evidence/` with a UTC timestamp. That design
choice is itself part of the implementation: it is what makes the difference between a
claim and a record.

## 2.2 Provisioning sequence

1. Target and assessment host started; target adapters limited to the authorised segment.
2. Recovery point created **before** any active test: the stand-in is rebuilt from
   `scripts/standin_target.sh` (`.standin/` is disposable), and the hardening step writes
   its own backup directory before it changes a file.
3. Baseline captured: host, OS, kernel, interfaces, routes, tool versions (`preflight`).
4. Reachability confirmed before any active test: the landing page returned 200 and the FTP
   service returned its banner (Section 2.4). A non-responding target stops the test. The
   full nmap sweep was not available on this host — Section 3.1 records that gap.
5. Testing proceeded through the phases that the available tooling allowed — service
   banner capture, application scanning, validation, mitigation and retest — each phase
   writing its own artefacts.

## 2.3 Environment and tooling

<!-- TABLE:environment -->

Every entry above is taken from `evidence/*_preflight.txt`. Tool versions matter to the
comparison in Section 3: scanner behaviour is version- and configuration-dependent, which
is exactly the caution raised by the Part 1 literature review (Alsaleh et al., 2017;
Alazmi & Conte de Leon, 2022).

## 2.4 Verified service inventory

<!-- TABLE:services -->

The inventory lists only services the group observed. It is deliberately not copied from
the vendor's example list: Part 1 §2.2 makes the point that a published sample is not
evidence about this VM. Where a banner did not support a reliable version, the cell
records the uncertainty instead of a guess.


---

# 3. Practical tests and comparison of results

## 3.1 Test matrix

| Phase | Tool and settings | Coverage | Duration | Evidence |
|---|---|---|---|---|
| Discovery (hosts) | `nmap -sn -n` on the segment | which hosts answer | not run — `nmap` absent on the analysis host | — |
| Discovery (ports) | `nmap -Pn --top-ports 1000 -T4`, then `-p- --min-rate 2000` | all 65,535 TCP ports | not run — `nmap` absent | — |
| Service/version | `nmap -sV --version-all -O --script=banner` on the open set | version identification | not run — `nmap` absent | — |
| Exposure | NSE `vuln`, `ftp-anon`, `ftp-vsftpd-backdoor`, `smb-*`, `http-enum` | known-bad patterns | not run — `nmap` absent | — |
| Web server | Nikto (if available), bounded at 180 s | server misconfiguration and files | not run — Nikto absent | — |
| Web application | Wapiti 3.1.8, default module set, 240 s budget | injectable parameters, disclosure | 6 s | `evidence/20261130T230002Z_web_wapiti_report.txt` |
| Validation | manual protocol proof (`curl`) per finding | whether the weakness is real | 1 s | `evidence/20261130T225742Z_validate_*.txt` |
| Mitigation | `harden_target.sh apply` via `lab.sh mitigate --yes` | reversible hardening of the stand-in | 6 s | `evidence/20261130T231111Z_mitigate_standin.txt` |
| Retest | the same four proof-of-concept checks, plus the `/debug` route | whether the change worked | 6 s | `evidence/20261130T231117Z_retest_*.txt` |

The availability of the tools decided which paths could run: `nmap` and Nikto were not
installed on the analysis host, Wapiti was, and `curl` always is. The matrix records that
honestly rather than filling the gaps with output that does not exist. `scripts/lab.sh
doctor` prints exactly this check — on this host it ends `ready for Branch B (nmap absent:
the port/service/NSE phases are unavailable …)` — and that absent entry is the reason the
report contains no port-scan evidence: the two remaining checking paths are the application
scanner and direct protocol interaction. A run on a host with `nmap` installed produces
the port, service and NSE rows without any change to the method — the commands are in
Appendix B.

Two checking paths actually ran on the same target: an application scanner and manual
protocol interaction. That is enough to compare automation against a human operator, but
not enough to compare NSE script output with either — which is stated as a limitation in
Section 7 rather than glossed over.

The application scanner was itself incomplete. Wapiti's run log records `Unable to find a
module named ssl` (`No module named 'humanize'`), so one of its own modules never executed;
`evidence/20261130T230002Z_web_wapiti.txt` keeps the warning. Installing the missing
dependency does not resolve it either — the module then asks for `sslyze` — so the honest
description is a scan with one module unavailable. That module inspects TLS, which this
target does not serve, so it cannot explain a miss on the four HTTP/FTP weaknesses; what it
does establish is that the run was partial, and the report says so rather than treating the
scanner's silence as a clean bill of health.

## 3.2 Findings

<!-- TABLE:findings -->

`status` is the outcome of the validation step, not the scanner's opinion: `Confirmed`
means a proof of concept reproduced the effect, `Unresolved` means the evidence was
insufficient or the attempt failed, `Rejected` means the candidate was tested and shown not
to apply, and `CANDIDATE` means it was never tested at all because the vulnerable image was
unavailable — those four rows are in the table so the gap is visible, not because they are
results. Negative results are kept because a scanner that reports a non-existent weakness
is itself a result, and because removing them would misrepresent the comparison.

## 3.3 Comparison between tools

<!-- TABLE:tool_comparison -->

The table is read column by column, not row by row:

- **Version detection versus vulnerability checking.** `nmap -sV` identifies a product
  and version; the CVE follows by inference. NSE `vuln` scripts test for the condition.
  When both agree, confidence is higher; when only the banner fires, the finding stays a
  candidate until the proof of concept decides. On this host that comparison could not be
  made, because `nmap` was not installed; the column is left as `not run` rather than
  filled from memory.
- **Server-side versus application-side scanning.** Nikto examines server configuration
  and files; Wapiti exercises parameters. On this target only Wapiti could be compared
  against manual review, and the result is the interesting part: Wapiti crawled four pages
  and reported three configuration weaknesses (no Content-Security-Policy,
  no `X-Frame-Options`, no `X-Content-Type-Options`) — none of which is in the finding
  table — while reporting **zero** of the four confirmed weaknesses (one module, `ssl`, was
  unavailable — Section 3.1; it inspects TLS and so does not explain the HTTP misses).
- **Why the four were missed, as far as the evidence shows.** Two independent restrictions
  in the default setup account for all four, and both are checkable. First, the two
  weaknesses a module exists for are behind modules Wapiti ships but does not enable:
  `wapiti --list-modules` lists `backup` ("uncover backup files") and `brute_login_form`
  ("attempt to login on authentication forms using known weak credentials") *without* the
  "used by default" marker that the eleven modules in this run carry. Second, the run log
  shows a crawl, and the application links only to `/upload/` and `/backup/`
  (`scripts/standin_target.sh`): `/login`, `/admin` and `/debug` are not linked from any
  page, and the upload directory renders a listing rather than a form, so `upload` had
  nothing to submit. The miss is therefore explained by default module
  selection and crawl reachability rather than by an unexplained blind spot — which is a
  more useful conclusion, because both are configuration decisions an operator controls.
- **What no tool found.** Every confirmed finding in Section 3.2 was reached by manual
  review. The scanner did not corroborate a single one. That is the practical form of the
  Part 1 argument: automation is evidence, not a conclusion, and its silence is not
  evidence of absence.
- **What only the tool found.** Wapiti reported three header observations that the manual
  plan did not look for: a missing Content-Security-Policy and two missing security headers.
  They are reported here as observations, not as findings, because none was assigned a
  rating or validated as exploitable — but they are exactly the class of result that makes
  a scanner worth running alongside a checklist.
- **Disagreement.** No tool reported anything the proof of concept had to reject, so the
  row for a false positive stays empty. That is a statement about this target, not about
  the tool's accuracy: four planted weaknesses on one loopback service is far too small a
  sample to estimate any error rate, and no such estimate is offered.

Because the sample is one host with a handful of findings, the comparison supports
statements about coverage on this target and nothing stronger. Any percentage derived
from it would have a denominator too small to be meaningful, so none is given.

## 3.4 What the comparison implies for the method

The result is consistent with Part 1's design choice: discovery, analysis, validation and
prioritisation are separate steps because they produce different kinds of evidence. The
practical phase also exposed the cost of that choice — manual validation is the slowest
step and the one most easily abandoned under time pressure, which is exactly why it is a
separate phase with its own evidence requirement rather than a note inside a scanner
report.


---

# 4. Prototype validation

## 4.1 Validation protocol

Every candidate passed through the same five steps before it could be called a finding:

1. **Restate the claim** in one sentence, with the exact observation that produced it
   (banner, script output, response body).
2. **Predict the observable** that would prove or refute it (an accepted session, a file
   that appears in a listing, an authenticated page that returns data).
3. **Run the minimum action** that produces that observable — no escalation, no
   persistence, nothing outside the target.
4. **Capture the proof** verbatim into `evidence/`, including the command and its
   timestamp.
5. **Restore** the pre-test state and confirm the restoration. On Branch B that is
   `harden_target.sh revert` (restores every file from its backup) or
   `standin_target.sh reset` (rebuilds the whole target from scratch); on Branch A it is
   the VirtualBox snapshot taken in Section 2.2.

The fifth step is what keeps this a controlled test. A proof of concept that leaves the
target modified makes the retest in Section 6 meaningless. On this run the one artefact a
proof of concept created — the `poc.txt` marker written through F-01 — was deliberately left
in place until the final `reset`, because undoing the upload directory's permissions before
the retest would have changed the state the retest was measuring. The rebuild afterwards is
the restore, and it is verifiable: `reset` deletes `.standin/` and re-provisions it from
`scripts/standin_target.sh`, so nothing from the test survives.

## 4.2 Proof of concept per finding

| ID | Claim | Minimal action | Proof captured | Outcome |
|---|---|---|---|---|
| F-01 | anonymous FTP, write permitted | login as `anonymous`, upload one marker file, list the directory | `UPLOAD OK`, then `-rw-r--r-- poc.txt` in the listing — `evidence/20261130T225742Z_validate_ftp_write.txt` | Confirmed |
| F-02 | backup file readable | one HTTP GET for the backup path | HTTP 200 with `$db_pass` and `$admin_api_key` in the body — `evidence/20261130T225742Z_validate_backup_file.txt` | Confirmed |
| F-03 | default administrator credential accepted | one POST with the documented default | HTTP 200, `Set-Cookie: session=…`, `"role": "administrator"` — `evidence/20261130T225742Z_validate_weak_login.txt` | Confirmed |
| F-04 | verbose traceback | one GET to the failing route | HTTP 500 with a full Flask traceback — `evidence/20261130T225742Z_validate_debug_trace.txt` | Confirmed |
| F-05 | vsftpd 2.3.4 backdoor (if present) | framework `check`, then `run`, then one command in the returned session | resource script written to `msf/01_vsftpd_234_backdoor.rc`; never executed — no Metasploitable 2 VM and no `msfconsole` on this host | Not tested |

The resource script for F-05 is stored in `msf/` **unexecuted**, and says so, so that the
module, payload, target and port can be reviewed against the plan: `msfconsole` was not
installed and there was no Metasploitable 2 VM to point it at. A script that was never run
is documentation of intent, not evidence of a finding, which is why F-05 carries the status
`CANDIDATE` and no score. Had it run, the rule was: a `check` returning `vulnerable` without
a session is an indicator, not a demonstration, and the row would have stayed `Unresolved`.

## 4.3 Rejected and unresolved candidates

No candidate was rejected on this target: the four weaknesses that were tested all reproduced,
and the four Branch A candidates were never reached because the vulnerable image and the
framework were not available. The empty rejected-row set is therefore a statement about
coverage, not about accuracy — a scanner that reported nothing on this host cannot be
assessed for false positives from this sample. Candidates that *were* excluded at the
planning stage, because the version banner did not support them or because the target
lacked the service, are listed in Section 3.3 as `not run` rather than silently dropped.

## 4.4 Safety of the validation step

No persistence mechanism was installed, no data outside the target was read or written, and
no denial-of-service action was attempted. The only state the proof of concept created was
one marker file inside the stand-in's own writable upload directories (`poc.txt`), and the
whole target is disposable: `standin_target.sh reset` removes it, `harden_target.sh revert`
restores the pre-hardening files. The restore was verified by re-running the service check
before the retest, which is why `evidence/20261130T231117Z_retest_*.txt` starts from a known
state rather than from whatever the last probe left behind.

---

# 5. Risk assessment

## 5.1 Applying the project heuristic

Part 1 defines `R = L × I` with `I = max(I_C, I_I, I_A)`, both factors rated 1–5, and
bands 1–4 Low, 5–9 Moderate, 10–16 High, 17–25 Critical. The heuristic is a
prioritisation aid, deliberately kept separate from CVSS technical severity: CVSS
describes the weakness, the heuristic describes what the weakness means for the pilot
service. Where a CVSS vector is recorded in the findings table, it is quoted as evidence
and is not used to derive `R`.

`build_report.py` checks every row: it recomputes `L × max(I)` and reports any row whose
declared score or band disagrees with the formula. That check is part of the method, not
a formatting convenience — an inconsistent risk register is worse than an empty one.

## 5.2 Risk register

<!-- TABLE:risk_register -->

## 5.3 Interpretation

Three observations follow from the register rather than from the scanners:

- The highest-scoring items are not necessarily the highest CVSS items. A readable backup
  file with synthetic credentials scores lower than an unauthenticated write path, because
  integrity and availability consequences in a merchant-facing service outweigh the
  disclosure of data that is not real.
- Likelihood is bounded by reachability. A weakness reachable from the assessment segment
  without credentials is rated more likely than one that requires an authenticated
  position, and the register records that reasoning in the rationale column.
- The register is explicitly a pilot artefact. Its ratings describe one legacy host
  standing in for a Bazaar service; they are not a city-level risk assessment, and Part 1
  §6.2 already sets out why that distinction must be preserved.


---

# 6. Mitigation and retest

## 6.1 Changes applied

`scripts/harden_target.sh` applies the changes below and backs up every file it touches;
`--revert` restores the backups. The mitigation is scripted so that the retest compares a
documented before-state with a documented after-state.

| Finding | Change applied | Scope | Rollback |
|---|---|---|---|
| F-01 | anonymous FTP disabled; upload directory made non-writable | FTP service | script `--revert`, file backup |
| F-02 | backup file moved out of the web root into the hardening backup; upload directory made read-only | web content | file backup |
| F-03 | hard-coded administrator password and session token rotated to random values (the account still exists) | application config | file backup |
| F-04 | verbose Flask error handler replaced with a generic 500 page | application code | file backup |
| F-05 | FTP package replaced / service disabled (Branch A only) | host packages | snapshot |

Mitigation here means *removing the exposure*, not hardening the host in general. A
production Bazaar deployment would also need a patching policy, configuration baselines
and monitoring; Part 1 §6 covers those, and this lab does not claim to demonstrate them.

## 6.2 Retest

| Finding | Before (evidence) | After (evidence) | Result |
|---|---|---|---|
| F-01 | anonymous login + upload accepted (`…_validate_ftp_anon.txt`, `…_validate_ftp_write.txt`) | `curl: (67) Access denied: 530` (`20261130T231117Z_retest_ftp_anon.txt`); upload refused (`…_retest_ftp_write.txt`) | Closed |
| F-02 | HTTP 200 with PHP source (`…_validate_backup_file.txt`) | `http_status=500` (`…_retest_backup_file.txt`) | Closed |
| F-03 | HTTP 200, `role=administrator` (`…_validate_weak_login.txt`) | `http_status=401` (`…_retest_weak_login.txt`) | Closed |
| F-04 | HTTP 500 with traceback (`…_validate_debug_trace.txt`) | `<h1>500 Internal Server Error</h1>` and no traceback (`…_retest_debug_trace.txt`) | Closed |
| F-05 | not tested | not tested | Not assessed |

The port and service half of the retest could not run: `nmap` is absent, and the script
records that as `20261130T231117Z_retest_nmap_skipped.txt` instead of leaving a silent gap.
The four application-level checks do not depend on it.

Two after-states need one sentence of context so the status codes are not over-read. The
backup-file probe returns `500`, not `404`, because the stand-in has no 404 route; the probe
records only the status line, so the claim it supports is "the file is no longer served",
not "the server answers 404". The FTP write probe returns the same `530` as the anonymous
read, because write permission was dropped together with anonymous access rather than left
to the directory mode alone.

The retest re-ran the check that produced the original proof, not a weaker one. A finding
counts as closed only when the original observable can no longer be produced.

## 6.3 Residual risk

The register carries a residual rating for each of the four confirmed findings. Two points
follow:

- Mitigation reduced likelihood more than impact. F-01 and F-03 move from Critical to Low
  and Moderate respectively because the *access path* is gone, while the underlying
  capability (an upload directory, an administrator account) still exists. If an attacker
  obtained a credential, F-03's impact would be the same as before; the register says so
  rather than implying the consequence was removed.
- F-04's original rating was Moderate because the traceback was reachable by anyone on the
  segment; the residual is Low because the page now returns a generic 500. The information
  that the route exists is still there, so the score is Low rather than zero.
- F-02's original rating was High only because the exposed values were synthetic and the
  file was reachable; the residual is Low, but only as long as the file stays out of the
  document root. A copy of that file containing real database credentials would rate
  `I=5`, and removing today's file would not stop tomorrow's backup from being copied into
  the web root. That is a process control, not a file deletion, and it is recorded as the
  residual reason.

F-05 to F-08 carry no residual rating because they were never confirmed. Leaving the cells
empty is deliberate: a residual score for an untested finding would be invented.

---

# 7. Limitations and threats to validity

1. **One host, one build.** The sample is a single deliberately vulnerable host. Findings
   describe that build; they do not generalise to "legacy services in Lucid Jungles".
2. **Substitution of the target.** The target was **not** Metasploitable 2. It is the
   locally built stand-in in `scripts/standin_target.sh`: a Flask service and a pyftpdlib
   server on loopback, into which four weaknesses were deliberately planted (anonymous FTP
   write, an exposed backup file, a default administrator credential, a verbose traceback).
   A stand-in reproduces the *categories* of weakness at smaller scale; it is not the same
   system, it has no operating-system layer, no SMB, no distcc and no Tomcat, and it cannot
   stand in for CVE-2011-2523 or CVE-2007-2447. Nothing in this report claims that a
   finding transfers to the original image; the Branch A candidates stay `CANDIDATE`
   precisely because they were not tested.
3. **Tool availability and dependence.** `nmap`, Nikto and Metasploit were not installed on
   the analysis host, so the network-scanning and server-scanning paths did not run at all;
   only the application scanner and direct protocol interaction did (Section 3.1). Results
   also depend on the versions and settings in Section 2.3: a different scanner build, timing
   template or timeout changes what is reported, and Wapiti's silence on four planted
   weaknesses is a property of its crawl-and-form heuristics as much as of this target.
   Wapiti also failed to load its `ssl` module on this host (missing `humanize`, then
   `sslyze`), recorded in its run log, so its coverage was reduced before it ever reached the
   target.
4. **Small denominators.** Counts are single digits. No precision, recall or
   false-positive rate is estimated from them.
5. **Heuristic ratings are judgements.** `L` and `I` are reasoned values, not measurements;
   the rationale column exists so a reader can disagree specifically rather than in general.
6. **Time-bounded web scanning.** Wapiti ran under a fixed time budget (240 s, used 6 s);
   Nikto would have run under a 180 s budget had it been installed. Longer runs might find
   more; the budget is recorded so the result stays interpretable.
7. **Not tested at all.** Denial of service, social engineering, physical access,
   supply chain and cloud configuration were out of scope in Part 1 and remain so.


---

# 8. Conclusions

The practical phase exercised the Part 1 method on an authorised, isolated target and
produced timestamped evidence for each phase it could run. Of the four checking paths
planned, two ran: an application scanner and manual protocol interaction. They disagreed
completely. Wapiti reported three configuration weaknesses — none of them among the four
confirmed findings — and missed every planted weakness, with one of its own modules failing
to load before the crawl; manual review confirmed all four and corroborated nothing from the
scanner. That is a sharper result than agreement would
have been: it shows that a clean automated report is not evidence that a service is clean,
which is exactly the caution the Part 1 review drew from Alsaleh et al. (2017) and Alazmi
and Conte de Leon (2022).

The mitigation and retest close the loop that Part 1 could only describe. All four confirmed
findings closed under the scripted hardening, and the register still records residual risk
for each of them rather than declaring the pilot secure — the more defensible position for
a training environment standing in for a city service.

In numbers, and with the caveat that the denominators are in the single digits: eight
candidates were recorded, four were confirmed by a proof of concept, none was rejected, and
four were never tested because the vulnerable image and the supporting tools were not
available. All four confirmed findings closed on retest. Those counts describe this target
and this set of tools; they are not a measure of scanner accuracy.

---

# 9. References

Abdulghaffar, A., et al. (2023). *A comparison of web vulnerability scanners.*

Alazmi, S., & Conte de Leon, D. (2022). A systematic literature review on the
characteristics of black-box web vulnerability scanners. *International Journal of
Information Security*, 21, 445–473.

Alsaleh, M., Alomar, N., Alshreef, M., Alarifi, A., & Al-Salman, A. (2017).
Performance-based comparative analysis of vulnerability assessment tools.
*Computers & Security*, 70, 363–388.

OWASP Foundation. (2021). *OWASP Top 10:2021*.

Scarfone, K., Souppaya, M., Cody, A., & Orebaugh, A. (2008). *Technical guide to
information security testing and assessment* (NIST SP 800-115). National Institute of
Standards and Technology.

These are the subset of the Part 1 bibliography that this document cites; the complete
list, with DOIs, is in `../Theoretical Report/references.bib`.


---

# Appendix A — Evidence index

<!-- TABLE:evidence_index -->

Each artefact was produced by `scripts/lab.sh` and carries a UTC timestamp in its name.
`lab.sh collect` writes `SHA256SUMS_<timestamp>.txt` in the project root — the per-file list
plus the hash of the zip — and the same per-file list inside
`evidence_bundle_<timestamp>.zip`. That gives two independent checks: `shasum -a 256 -c
SHA256SUMS_<timestamp>.txt` in the project root verifies the live tree and the zip, and the
same command inside the extracted bundle verifies the submitted copies (`sha256sum -c` on
Linux). Nothing in the bundle is altered or redacted on the way in, so the two must agree;
every credential shown is synthetic.

# Appendix B — Commands used

```bash
./scripts/lab.sh doctor                 # confirm the required tools exist
./scripts/lab.sh preflight              # baseline: host, OS, kernel, routes, tool versions
./scripts/lab.sh discover 127.0.0.1     # host sweep, top ports, full TCP sweep
./scripts/lab.sh scan 127.0.0.1         # service and version identification
./scripts/lab.sh vuln 127.0.0.1         # NSE vulnerability and exposure checks
./scripts/lab.sh web 127.0.0.1 8081     # Nikto and Wapiti against the web service
./scripts/lab.sh validate 127.0.0.1     # proof of concept, or the framework resource script
./scripts/lab.sh mitigate --yes         # apply the hardening script to the stand-in
./scripts/lab.sh retest 127.0.0.1       # repeat the original checks
./scripts/lab.sh collect                # zip + SHA256SUMS_<timestamp>.txt over evidence/
```

`RUNBOOK.md` gives the same sequence with expected output, timings, and fixes for the
failures that actually occurred. The two `nmap` phases are listed above for completeness:
on this host they exit with "nmap not found" because the tool was never installed, and
that absence is recorded in Section 3.1 rather than covered up. On Branch A the same
commands run against `192.168.56.101`, and the trust boundary is the host-only segment
described in Part 1, §2.2.
