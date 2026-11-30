# Demo video — script and shot list (4 min 20 s scripted, hard cap 5 min)

One presenter, one screen, screen recording with voice. Nothing here is a mock-up: every
file named below exists in `evidence/` from the run of 30 November 2026. If the live
commands misbehave on the day, cut to the recorded file and say so — that is faster and
more honest than debugging on camera.

**Before you press record**

```bash
bash scripts/standin_target.sh status     # :8081 and :2121 listening, planted state intact
open report_part2.pdf                     # page with the findings table, ready in a tab
ls evidence | sort                        # the artefact list, in a second tab
```

Terminal font at least 16 pt, window 100 columns, no notifications, and the report open in
a split so the audience sees claim → evidence in the same frame. Say your names in the
first ten seconds; the marker needs to know who is speaking.

---

## Shot 1 — what this is (0:00 – 0:25)

**Show:** title card, then the terminal with the repository root.

**Say:** "Group [names]. This is the practical part of our SRSI assessment. The approved
target was Metasploitable 2, and we could not provision that image in the delivery window.
Instead of inventing output, we built a stand-in with four deliberately planted weaknesses
and ran the same method against it. Everything on screen is a file in `evidence/`, with a
UTC timestamp."

## Shot 2 — the target, and the honesty statement (0:25 – 0:55)

**Show:** `bash scripts/standin_target.sh status`, then `start` if it is not running; the
exposure summary line it prints (`ftp-anon=yes backup-file=yes admin-admin=yes
debug-traceback=yes`).

**Say:** "This is the lower branch of our plan. A Flask service on 8081 and a pyftpdlib
server on 2121, both on loopback, nothing reachable off this machine. Four weaknesses were
planted on purpose: anonymous FTP with write access, an exposed backup file, a default
administrator credential, and a verbose traceback. The summary line is computed from the
files on disk, so it cannot claim a weakness that is not there."


## Shot 3 — one weakness, proven by hand (0:55 – 1:35)

**Show:** `cat evidence/20261130T225742Z_validate_ftp_anon.txt`, then the `UPLOAD OK` and
`-rw-r--r-- poc.txt` lines in `…_validate_ftp_write.txt`, then `…_validate_weak_login.txt`
with `"role": "administrator"`.

**Say:** "Each finding had to survive a proof of concept before it entered the report. For
F-01 the proof is a real upload that then appears in the listing — that is integrity, not
just disclosure. For F-03 it is a POST with the documented default that comes back with an
administrator session cookie. A scanner alert is a candidate; this is what turns it into a
finding."

## Shot 4 — the result that matters: the scanner missed all four (1:35 – 2:25)

**Show:** the vulnerability section of `evidence/20261130T230002Z_web_wapiti_report.txt`,
then its three header findings (no CSP, no X-Frame-Options, no X-Content-Type-Options),
then `templates/tool_comparison.csv`.

**Say:** "Wapiti crawled four pages in six seconds. It reported three configuration
weaknesses — all real, none of them one of our four findings. It found zero of the four
planted weaknesses. That disagreement is the point of the report: a clean automated report
is not evidence that the service is clean. With four findings we do not estimate scanner
precision — we say what we saw."

## Shot 5 — mitigate, then retest (2:25 – 3:05)

**Show:** `bash scripts/lab.sh mitigate --yes` (no target argument: hardening runs on the
stand-in in place), then side by side
`20261130T225742Z_validate_weak_login.txt` and `20261130T231117Z_retest_weak_login.txt`
(`http_status=401`), plus `…_retest_ftp_anon.txt` with `curl: (67) Access denied: 530`.

**Say:** "The hardening is a script, and it is reversible: it writes a backup directory
before it changes a file. Then we retest with the same probes. Anonymous FTP is refused,
the backup file is gone, the default credential is rejected, and the traceback is replaced
by a generic error page. Four of four closed — and we show the gap too: the retest could
not run nmap because it is not installed, so the script recorded a skipped step
(`…_retest_nmap_skipped.txt`) instead of a silent hole."

## Shot 6 — the risk table and what stays open (3:05 – 3:35)

**Show:** the findings and risk-register pages of `report_part2.pdf`. Point at the residual
column.

**Say:** "Severity is contextual: R equals L times I, and the rationale column explains
each number. After mitigation three findings drop to Low and the fourth to Moderate, but
the capability underneath is still there — the upload directory still exists, the
administrator account still exists. The register says that instead of declaring the pilot
secure. F-05 to F-08 stay CANDIDATE with no score at all, because we never tested them."

## Shot 7 — evidence integrity and the build (3:35 – 4:05)

**Show:** `python3 build_report.py` (prints `placeholder rows remaining: 0`,
`candidate rows (planned, not tested): 4`), then `cat evidence/report_build_status.txt`,
then `bash scripts/lab.sh collect` and `shasum -a 256 -c SHA256SUMS_<stamp>.txt` in the
project root — 51 lines, every one `: OK`, including the zip — then the same check inside the
extracted bundle.

**Say:** "The report is generated from CSVs, not typed. Any TBD stamps the build as a draft
and exits non-zero; a candidate row is listed by name, so the gap stays visible. The evidence
is hashed twice — the root manifest verifies this tree and the zip, the copy inside verifies
what a marker receives. Every claim in the PDF points at one of
these artefacts."

## Shot 8 — close (4:05 – 4:20)

**Say:** "To summarise: four weaknesses confirmed by proof of concept, four closed by
scripted, reversible hardening, four planned findings left honestly untested, and a scanner
that found none of the planted issues — we show why: the modules for two of them are off by
default. The deliverable is the report, the evidence bundle and these scripts. Thank you."

---

## If something goes wrong on camera

| Symptom | Keep recording, do this |
|---|---|
| `standin_target.sh status` shows nothing listening | `bash scripts/standin_target.sh start`, then say "it was stopped after the run; starting it again does not re-plant anything that hardening removed" |
| A live command is slow | cut to the matching `evidence/` file and narrate it — the recording documents the work, it is not a live performance |
| Wapiti hangs on the day | skip the live scan, show `20261130T230002Z_web_wapiti_report.txt` |
| The PDF will not open | show `report_part2_built.md` in the editor; the tables are identical |
| You run past 4:30 | drop Shot 7 entirely; keep Shots 3, 4 and 5 — they carry the marks |

## Timing and words

≈ 540 spoken words at a calm 140 words per minute is about 3 min 50 s; the shot headings
add roughly 30 s for pauses and for command output to scroll, which is where the 4 min 20 s
comes from. If you are asked for 3 minutes, drop Shot 2 (say the honesty statement over
Shot 1) and Shot 7. Rehearse Shots 4 and 5 twice: they are the two shots that the rubric's
*Practical tests and comparisons* and *Prototype validation* marks hang on. A phone camera
pointed at the screen is acceptable; silence is not — the marks are for the explanation,
not the footage.
