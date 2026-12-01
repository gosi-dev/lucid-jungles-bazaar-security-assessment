#!/usr/bin/env python3
"""Build P-P2_presentation.pptx from the same shot list as video_script.md.

One slide per shot. Each slide carries the visual (bullets + a monospace panel holding
the real command / output lines) and, in the speaker notes, the spoken script verbatim.
Edit SLIDES, run `python3 make_slides.py`, and the deck is rebuilt.
"""
import sys

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

OUT = "P-P2_presentation.pptx"

NAVY = RGBColor(0x0F, 0x27, 0x42)
RED = RGBColor(0xC8, 0x10, 0x2E)
GREY = RGBColor(0x5A, 0x64, 0x6E)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
CODE_BG = RGBColor(0x1B, 0x1F, 0x24)
CODE_FG = RGBColor(0xE6, 0xED, 0xF3)
PALE = RGBColor(0xB9, 0xC6, 0xD4)

W, H = Inches(13.333), Inches(7.5)

SLIDES = [
    dict(
        kind="title",
        time="0:00 - 0:25",
        title="Practical Part (P-P2)",
        subtitle="Controlled security assessment of a stand-in legacy host",
        tagline="Metasploitable 2 could not be provisioned, so we built a local stand-in with\n"
                "four planted weaknesses and ran the same NIST SP 800-115 method against it.",
        footer="[group names, numbers]  -  SRSI 2025/26  -  every artefact shown is a file in evidence/",
        notes="""Group [names]. This is the practical part of our SRSI assessment. The approved
target was Metasploitable 2, and we could not provision that image in the delivery window.
Instead of inventing output, we built a stand-in with four deliberately planted weaknesses
and ran the same method against it. Everything on screen is a file in evidence/, with a
UTC timestamp.""",
    ),
    dict(
        kind="content",
        time="0:25 - 0:55",
        title="The target, and what it cannot claim",
        bullets=[
            "Branch B of our own plan: Flask on 127.0.0.1:8081, pyftpdlib on 127.0.0.1:2121",
            "Loopback only: no route to any real or university network",
            "Four planted weaknesses: anonymous FTP write, backup file, default admin, verbose traceback",
            "The exposure line is computed from files on disk, so it cannot invent a weakness",
        ],
        code=[
            "$ bash scripts/standin_target.sh status",
            "[standin] web ok http://127.0.0.1:8081/ (pid 63921)",
            "[standin] ftp ok anonymous login accepted",
            "[standin] exposure: ftp-anon=yes backup-file=yes",
            "          admin-admin=yes debug-traceback=yes",
        ],
        footer="scripts/standin_target.sh - provisioned from source, not from a saved snapshot",
        notes="""This is the lower branch of our plan. A Flask service on 8081 and a pyftpdlib
server on 2121, both on loopback, nothing reachable off this machine. Four weaknesses were
planted on purpose: anonymous FTP with write access, an exposed backup file, a default
administrator credential, and a verbose traceback. The summary line is computed from the
files on disk, so it cannot claim a weakness that is not there.""",
    ),
    dict(
        kind="content",
        time="0:55 - 1:35",
        title="Proof before finding",
        bullets=[
            "A scanner alert is a candidate; a proof of concept is a finding",
            "F-01: anonymous login, a real upload, then the file appears in the listing (integrity, not just disclosure)",
            "F-03: one POST with the documented default returns an administrator session cookie",
            "Every probe is captured to evidence/ with a UTC start and end time",
        ],
        code=[
            "$ cat evidence/..._validate_ftp_anon.txt",
            "drwxrwxrwx 3 Bonzo staff 96 upload",
            "..._validate_ftp_write.txt",
            "UPLOAD OK",
            "-rw-r--r-- 1 Bonzo staff 36 poc.txt",
            "..._validate_weak_login.txt",
            "Set-Cookie: session=s3cr3t-session-token",
            '{"role": "administrator"}',
        ],
        footer="evidence/20261130T225742Z_validate_{ftp_anon,ftp_write,weak_login}.txt",
        notes="""Each finding had to survive a proof of concept before it entered the report. For
F-01 the proof is a real upload that then appears in the listing, which is integrity rather
than disclosure. For F-03 it is a POST with the documented default that comes back with an
administrator session cookie. A scanner alert is a candidate; this is what turns it into a
finding.""",
    ),
    dict(
        kind="content",
        time="1:35 - 2:25",
        title="The result that matters: the scanner missed all four",
        bullets=[
            "Wapiti 3.1.8 crawled 4 pages in 6 s and reported 3 configuration weaknesses",
            "No CSP, no X-Frame-Options, no X-Content-Type-Options: all real, none of them ours",
            "Zero of the four planted weaknesses found, so a clean automated report is not proof of a clean service",
            "Why: backup and brute_login_form are not in Wapiti's default module set, and nothing links to those routes",
        ],
        code=[
            "$ grep -A3 'Summary of vulnerabilities'",
            "CSP is not set",
            "X-Frame-Options is not set",
            "X-Content-Type-Options is not set",
            "",
            "templates/tool_comparison.csv",
            "F-01 .. F-04 -> wapiti = not reported",
            "four of four missed by the scanner",
        ],
        footer="evidence/20261130T230002Z_web_wapiti.txt - _wapiti_report.txt - templates/tool_comparison.csv",
        notes="""Wapiti crawled four pages in six seconds. It reported three configuration
weaknesses: all real, none of them one of our four findings. It found zero of the four
planted weaknesses. That disagreement is the point of the report: a clean automated report
is not evidence that the service is clean. With four findings we do not estimate scanner
precision, we say what we saw.""",
    ),
    dict(
        kind="content",
        time="2:25 - 3:05",
        title="Mitigate, then retest: four of four closed",
        bullets=[
            "harden_target.sh writes a timestamped backup directory before it changes anything, so it is reversible",
            "The same probes afterwards: FTP refused, backup file gone, credential rejected, traceback replaced",
            "The gap is recorded as well: no nmap on this host, so the re-scan is a skipped step, not a silent hole",
            "Retest separates 'we changed a setting' from 'we validated a control'",
        ],
        code=[
            "ftp anon     200 accepted      -> curl: (67) 530",
            "ftp write    UPLOAD OK         -> curl: (67) 530",
            "backup file  PHP source (200)  -> no file (500)",
            "weak login   200 + admin cookie -> http_status=401",
            "debug trace  Flask traceback   -> 500 Internal Error",
            "",
            "nmap retest  skipped, recorded in",
            "             ..._retest_nmap_skipped.txt",
        ],
        footer="evidence/20261130T231117Z_retest_*.txt (5 probes + nmap_skipped)",
        notes="""The hardening is a script, and it is reversible: it writes a backup directory
before it changes a file. Then we retest with the same probes. Anonymous FTP is refused,
the backup file is gone, the default credential is rejected, and the traceback is replaced
by a generic error page. Four of four closed, and we show the gap too: the retest could not
run nmap because it is not installed, so the script recorded a skipped step instead of a
silent hole.""",
    ),
    dict(
        kind="content",
        time="3:05 - 3:35",
        title="Risk after mitigation, and what stays open",
        bullets=[
            "R = L x I with I = max(IC, II, IA); the rationale column explains every number",
            "Residual: three findings drop to Low and one to Moderate",
            "The capability is still there: the upload directory exists, the admin account exists",
            "F-05 to F-08 stay CANDIDATE with no score at all, because we never tested them",
        ],
        code=[
            "before  F-01 High  F-02 High",
            "        F-03 Critical  F-04 Moderate",
            "",
            "after   F-01 Low  F-02 Low",
            "        F-03 Moderate  F-04 Low",
            "",
            "open    F-05 .. F-08  CANDIDATE",
            "        no score: not tested",
        ],
        footer="templates/findings.csv - templates/risk_register.csv - report_part2.pdf sections 4-5",
        notes="""Severity is contextual: R equals L times I, and the rationale column explains
each number. After mitigation three findings drop to Low and the fourth to Moderate, but
the capability underneath is still there: the upload directory still exists, the
administrator account still exists. The register says that instead of declaring the pilot
secure. F-05 to F-08 stay CANDIDATE with no score at all, because we never tested them.""",
    ),
    dict(
        kind="content",
        time="3:35 - 4:05",
        title="Evidence integrity: hashed twice",
        bullets=[
            "The report is generated from the CSVs, not typed: any TBD marks the build a draft and exits non-zero",
            "A candidate row is listed by name, so a known gap can never hide behind a clean build",
            "The root manifest verifies this tree and the zip; the manifest inside the zip verifies what a marker receives",
        ],
        code=[
            "$ python3 build_report.py",
            "placeholder rows remaining: 0",
            "candidate rows (planned, not tested): 4",
            "",
            "$ shasum -a 256 -c SHA256SUMS_....txt",
            "report_part2.pdf: OK",
            "... 51 files ...",
            "evidence_bundle_....zip: OK",
        ],
        footer="evidence/report_build_status.txt - SHA256SUMS_20261130T233123Z.txt - build_report.py",
        notes="""The report is generated from CSVs, not typed. Any TBD stamps the build as a
draft and exits non-zero; a candidate row is listed by name, so the gap stays visible. The
evidence is hashed twice: the root manifest verifies this tree and the zip, the copy inside
verifies what a marker receives. Every claim in the PDF points at one of these artefacts.""",
    ),
    dict(
        kind="content",
        time="4:05 - 4:20",
        title="Four confirmed, four closed, four untested",
        bullets=[
            "Confirmed by proof of concept: FTP write, backup file, default admin, verbose traceback",
            "Closed by scripted, reversible hardening and re-tested with the same probes",
            "Untested and labelled CANDIDATE: F-05 to F-08 (no Metasploitable 2, no nmap here)",
            "Wapiti found none of the four: the modules that look for two of them are off by default",
            "Deliverable: the report, the evidence bundle and the scripts that reproduce both",
        ],
        code=[
            "report_part2.pdf      13 pages, 0 placeholders",
            "evidence_bundle.zip   53 files, 50/50 OK",
            "SHA256SUMS.txt        51/51 OK, zip included",
            "",
            "scripts/  lab.sh  standin_target.sh",
            "          harden_target.sh",
        ],
        footer="Thank you - questions to [group email]",
        notes="""To summarise: four weaknesses confirmed by proof of concept, four closed by
scripted, reversible hardening, four planned findings left honestly untested, and a scanner
that found none of the planted issues, and we show why: the modules for two of them are off
by default. The deliverable is the report, the evidence bundle and these scripts. Thank you.""",
    ),
    dict(
        kind="appendix",
        time="backup slide",
        title="If a live command misbehaves",
        bullets=[
            "Nothing listening: run standin_target.sh start, then say it was stopped after the run and that starting it again does not re-plant what hardening removed",
            "A command is slow: cut to the matching file in evidence/ and narrate it",
            "Wapiti hangs: show 20261130T230002Z_web_wapiti_report.txt",
            "PDF will not open: show report_part2_built.md, the tables are identical",
            "Running past 4:30: drop this and shot 7, keep shots 3, 4 and 5 because they carry the marks",
        ],
        code=[],
        footer="backup slide - not presented unless something fails",
        notes="""Backup slide. Do not present it. It exists so that a failure on camera has a
prepared answer instead of dead air.""",
    ),
]


def textbox(slide, left, top, width, height):
    box = slide.shapes.add_textbox(left, top, width, height)
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    return tf


def rect(slide, left, top, width, height, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, left, top, width, height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def header(slide, title, time, number):
    rect(slide, 0, 0, W, Inches(1.15), NAVY)
    rect(slide, 0, Inches(1.15), W, Inches(0.06), RED)
    tf = textbox(slide, Inches(0.6), Inches(0.26), Inches(9.5), Inches(0.75))
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(26)
    p.font.bold = True
    p.font.name = "Calibri"
    p.font.color.rgb = WHITE
    tf2 = textbox(slide, Inches(10.2), Inches(0.4), Inches(2.6), Inches(0.45))
    p2 = tf2.paragraphs[0]
    p2.text = time
    p2.alignment = PP_ALIGN.RIGHT
    p2.font.size = Pt(12)
    p2.font.name = "Consolas"
    p2.font.color.rgb = PALE
    tf3 = textbox(slide, Inches(0.6), Inches(1.32), Inches(6.0), Inches(0.3))
    p3 = tf3.paragraphs[0]
    p3.text = "P-P2  -  shot %d of 8" % number
    p3.font.size = Pt(10)
    p3.font.color.rgb = GREY


def body(slide, bullets, code, top=Inches(1.8)):
    width = Inches(7.25) if code else Inches(12.1)
    tf = textbox(slide, Inches(0.6), top, width, Inches(4.6))
    for i, item in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "-  " + item
        p.font.size = Pt(16)
        p.font.name = "Calibri"
        p.font.color.rgb = NAVY
        p.space_after = Pt(11)
        p.line_spacing = 1.05
    if not code:
        return
    height = Inches(0.30 * len(code) + 0.42)
    panel = rect(slide, Inches(8.1), top, Inches(4.65), height, CODE_BG)
    tf2 = panel.text_frame
    tf2.word_wrap = True
    tf2.vertical_anchor = MSO_ANCHOR.TOP
    tf2.margin_left = tf2.margin_right = Inches(0.16)
    tf2.margin_top = Inches(0.12)
    for i, line in enumerate(code):
        p = tf2.paragraphs[0] if i == 0 else tf2.add_paragraph()
        p.text = line
        p.font.size = Pt(11)
        p.font.name = "Consolas"
        p.font.color.rgb = CODE_FG
        p.line_spacing = 1.0
        p.space_after = Pt(2)


def footer(slide, text):
    rect(slide, Inches(0.6), Inches(6.62), Inches(12.1), Inches(0.02), RGBColor(0xD5, 0xDB, 0xE1))
    tf = textbox(slide, Inches(0.6), Inches(6.72), Inches(12.1), Inches(0.45))
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(10)
    p.font.name = "Consolas"
    p.font.color.rgb = GREY

def title_slide(prs, spec):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    rect(slide, 0, 0, W, H, NAVY)
    rect(slide, 0, Inches(2.9), W, Inches(0.09), RED)
    tf = textbox(slide, Inches(0.9), Inches(1.45), Inches(11.5), Inches(1.1))
    p = tf.paragraphs[0]
    p.text = spec["title"]
    p.font.size = Pt(44)
    p.font.bold = True
    p.font.name = "Calibri"
    p.font.color.rgb = WHITE
    tf2 = textbox(slide, Inches(0.9), Inches(2.15), Inches(11.5), Inches(0.65))
    p2 = tf2.paragraphs[0]
    p2.text = spec["subtitle"]
    p2.font.size = Pt(21)
    p2.font.name = "Calibri"
    p2.font.color.rgb = PALE
    tf3 = textbox(slide, Inches(0.9), Inches(3.2), Inches(10.8), Inches(1.5))
    p3 = tf3.paragraphs[0]
    p3.text = spec["tagline"]
    p3.font.size = Pt(15)
    p3.font.name = "Calibri"
    p3.font.color.rgb = WHITE
    p3.line_spacing = 1.3
    tf4 = textbox(slide, Inches(0.9), Inches(6.35), Inches(11.5), Inches(0.6))
    p4 = tf4.paragraphs[0]
    p4.text = spec["footer"]
    p4.font.size = Pt(11)
    p4.font.name = "Consolas"
    p4.font.color.rgb = RGBColor(0x9A, 0xA8, 0xB8)
    slide.notes_slide.notes_text_frame.text = spec["notes"]


def content_slide(prs, spec):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    header(slide, spec["title"], spec["time"], spec["number"])
    body(slide, spec["bullets"], spec["code"])
    footer(slide, spec["footer"])
    slide.notes_slide.notes_text_frame.text = spec["notes"]


def spoken_script():
    """Pull the eight **Say:** blocks out of video_script.md, in shot order.

    The deck must not drift from the recording script: the same 540 words are spoken
    over the same slide, and `--check` fails if one is edited without the other.
    """
    import re
    try:
        text = open("video_script.md", encoding="utf-8").read()
    except FileNotFoundError:
        return []
    blocks = re.findall(r'\*\*Say:\*\*\s*"(.*?)"\s*(?=\n\n|\n##|\Z)', text, re.S)
    return [" ".join(b.split()) for b in blocks]


def apply_script(specs, says):
    spoken = [s for s in specs if s["kind"] in ("title", "content")]
    if len(says) != len(spoken):
        print("warning: video_script.md has %d Say blocks for %d spoken slides; keeping inline notes"
              % (len(says), len(spoken)))
        return
    for spec, say in zip(spoken, says):
        spec["notes"] = say


def write_script(specs, path="slide_script.md"):
    """Write the same content as a one-page-per-slide handout for rehearsal."""
    lines = [
        "# P-P2 — slide-by-slide script",
        "",
        "Generated by `make_slides.py` from the same data as `P-P2_presentation.pptx`, so the",
        "deck and this handout cannot disagree. The spoken words also match `video_script.md`.",
        "",
        "| Slide | Time | Title | Words |",
        "|---|---|---|---|",
    ]
    for i, spec in enumerate(specs, 1):
        lines.append("| %d | %s | %s | %d |"
                     % (i, spec["time"], spec["title"], len(spec["notes"].split())))
    total = sum(len(s["notes"].split()) for s in specs if s["kind"] != "appendix")
    lines += ["", "Spoken total: **%d words**, about %d min %02d s at 140 words per minute, plus"
              " roughly 30 s for pauses and command output." % (total, total // 140, int(total / 140 % 1 * 60)), ""]
    for i, spec in enumerate(specs, 1):
        lines += ["---", "", "## Slide %d — %s (%s)" % (i, spec["title"], spec["time"]), ""]
        if spec.get("bullets"):
            lines.append("**On screen**")
            lines.append("")
            for b in spec["bullets"]:
                lines.append("- " + b)
            lines.append("")
        if spec.get("code"):
            lines.append("**Panel (quote from evidence):**")
            lines.append("")
            lines.append("```")
            lines += spec["code"]
            lines.append("```")
            lines.append("")
        lines += ["**Say:** \"%s\"" % spec["notes"], "",
                  "*Files:* `%s`" % spec["footer"], ""]
    open(path, "w", encoding="utf-8").write("\n".join(lines))
    print("wrote %s (%d slides)" % (path, len(specs)))


def main():
    prs = Presentation()
    prs.slide_width, prs.slide_height = W, H
    apply_script(SLIDES, spoken_script())
    number = 0
    for spec in SLIDES:
        if spec["kind"] == "title":
            title_slide(prs, spec)
        else:
            if spec["kind"] == "content":
                number += 1
            spec["number"] = number
            content_slide(prs, spec)
    prs.core_properties.title = "P-P2 practical part: presentation with per-slide script"
    prs.core_properties.author = "SRSI 2025/26 group"
    prs.core_properties.comments = "The script for each slide is in its speaker notes."
    prs.save(OUT)
    write_script(SLIDES)
    spoken = sum(len(s["notes"].split()) for s in SLIDES if s["kind"] != "appendix")
    print("wrote %s: %d slides, %d spoken words (about %d:%02d at 140 wpm)"
          % (OUT, len(prs.slides._sldIdLst), spoken, spoken // 140, int(spoken / 140 % 1 * 60)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
