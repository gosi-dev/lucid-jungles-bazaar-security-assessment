"""Convert one of the exercise markdown files to a PDF that mirrors the layout
of the reference file 'supervised_learning.pdf' (A4, Chromium print, monospace
code blocks with Pygments colours, matplotlib figures inline).

usage: python3 md2pdf.py "Supervised Learning Exercise.md" "out.pdf"
"""
import html
import os
import re
import subprocess
import sys
import tempfile

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer
from pygments.style import Style
import pygments.token as tok

CHROME = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'


class ExerciseStyle(Style):
    """Pygments colours measured from the reference PDF."""
    background_color = '#f5f5f5'
    default_style = '#212121'
    styles = {
        tok.Text: '#212121',
        tok.Comment: '#408080 italic',
        tok.Comment.Preproc: '#408080 italic',
        tok.Keyword: 'bold #008000',
        tok.Keyword.Constant: 'bold #008000',
        tok.Keyword.Type: 'bold #008000',
        tok.Operator: 'bold #aa22ff',
        tok.Operator.Word: 'bold #aa22ff',
        tok.Punctuation: '#0055aa',
        tok.Number: '#008800',
        tok.String: '#ba2121',
        tok.String.Doc: '#ba2121 italic',
        tok.Name: '#212121',
        tok.Name.Builtin: '#212121',
        tok.Name.Function: '#212121',
        tok.Name.Class: '#212121',
        tok.Name.Namespace: '#212121',
        tok.Name.Attribute: '#212121',
        tok.Name.Decorator: '#212121',
        tok.Error: '#212121',
    }


CSS = """
@page { size: A4; margin: 38pt 37.5pt 39.5pt 37.5pt; }

html { font-size: 14px; }

body {
  margin: 0;
  padding: 0 3.75pt;
  font-family: system-ui, BlinkMacSystemFont, "Segoe UI", Roboto,
               "Helvetica Neue", Arial, sans-serif;
  font-size: 10.5pt;
  line-height: 1.6;
  color: #000;
  orphans: 2;
  widows: 2;
}

h1, h2, h3, h4 { font-weight: 700; line-height: 1.25; color: #000;
                 break-after: avoid-page; page-break-after: avoid; }
h1 { font-size: 21.8pt; margin: 0 0 18pt; }
h2 { font-size: 18.1pt; margin: 30pt 0 12pt; }
h3 { font-size: 15.1pt; margin: 26pt 0 10pt; }
h4 { font-size: 12pt;    margin: 20pt 0 8pt; }

p { margin: 10pt 0; }
p:first-child { margin-top: 0; }

ul, ol { margin: 10pt 0; padding-left: 24pt; }
li { margin: 3pt 0; }
li > p { margin: 3pt 0; }

strong { font-weight: 700; }
em { font-style: italic; }

code {
  font-family: Menlo, Monaco, Consolas, "DejaVu Sans Mono", monospace;
  font-size: 9.2pt;
  color: #212121;
  background: #f5f5f5;
  border: 0.75pt solid #e0e0e0;
  border-radius: 2pt;
  padding: 0 1.5pt;
}

pre {
  margin: 10pt -3.75pt;
  padding: 4pt 2pt;
  background: #f5f5f5;
  border: 0.75pt solid #e0e0e0;
  break-inside: avoid-page;
  page-break-inside: avoid;
}
pre code {
  display: block;
  font-family: Menlo, Monaco, Consolas, "DejaVu Sans Mono", monospace;
  font-size: 9.8pt;
  line-height: 1.3;
  color: #212121;
  background: none;
  border: 0;
  padding: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
}

pre.long { break-inside: auto; page-break-inside: auto; }

table {
  border-collapse: collapse;
  margin: 12pt 0;
  font-size: 9.8pt;
  break-inside: avoid-page;
  page-break-inside: avoid;
}
/* long tables must be allowed to flow, otherwise a whole page is left empty */
table.long { break-inside: auto; page-break-inside: auto; }
table.long thead { display: table-header-group; }
tr { break-inside: avoid; page-break-inside: avoid; }
th, td { border: 0.75pt solid #e0e0e0; padding: 3pt 7pt; text-align: left; }
th { background: #f5f5f5; font-weight: 700; }
tbody tr:nth-child(even) td { background: #fafafa; }

figure { margin: 14pt 0 16pt; padding: 0; break-inside: avoid-page;
         page-break-inside: avoid; }
figure img { display: block; max-width: 100%; max-height: 330pt; }
figcaption { margin-top: 5pt; font-size: 8.5pt; font-style: italic;
             color: #666; }

blockquote { margin: 10pt 0; padding-left: 10pt;
             border-left: 2pt solid #e0e0e0; color: #333; }
hr { border: 0; border-top: 0.75pt solid #e0e0e0; margin: 18pt 0; }
a { color: #0055aa; text-decoration: none; }
.pb { break-before: page; page-break-before: always; }
"""


HTML_DOC = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
{body}
</body>
</html>
"""


def convert(md_path, pdf_path):
    with open(md_path, encoding='utf-8') as fh:
        src = fh.read()

    # 1. take the fenced blocks out so that markdown does not touch them
    blocks = []

    def stash(m):
        lang, code = m.group(1), m.group(2)
        blocks.append((lang, code))
        return '\n\n@@CODEBLOCK%d@@\n\n' % (len(blocks) - 1)

    src = re.sub(r'```(\w*)\n(.*?)```', stash, src, flags=re.S)
    if '```' in src:
        raise SystemExit('unbalanced code fence in %s' % md_path)

    # page breaks requested explicitly in the markdown
    src = src.replace('<!-- pagebreak -->',
                      '<div style="break-after: page; page-break-after: always;"></div>')

    # 2. markdown -> html (tables, lists, images, inline code, emphasis)
    body = markdown.markdown(src, extensions=['tables', 'sane_lists', 'attr_list'])

    # 3. figures: keep the alt text as a caption under the image
    body = re.sub(r'<p><img alt="([^"]*)" src="([^"]*)"\s*/?></p>',
                  r'<figure><img src="\2" alt="\1"><figcaption>\1</figcaption></figure>',
                  body)

    # 3b. tables with many rows are allowed to flow across pages
    def mark_long_tables(m):
        tab = m.group(0)
        rows = tab.count('<tr')
        if rows > 14:
            tab = tab.replace('<table>', '<table class="long">', 1)
        return tab

    body = re.sub(r'<table>.*?</table>', mark_long_tables, body, flags=re.S)

    # 4. put the code blocks back, highlighted like the reference PDF
    fmt = HtmlFormatter(nowrap=True, style=ExerciseStyle, noclasses=True)

    def expand(m):
        lang, code = blocks[int(m.group(1))]
        code = code.rstrip('\n')
        long_block = (code.count('\n') + 1) > 24
        cls = 'code long' if long_block else 'code'
        if lang == 'python':
            inner = highlight(code, PythonLexer(), fmt)
            return '<pre class="%s py"><code>%s</code></pre>' % (cls, inner)
        return '<pre class="%s"><code>%s</code></pre>' % (cls, html.escape(code))

    body = re.sub(r'<p>@@CODEBLOCK(\d+)@@</p>', expand, body)
    body = re.sub(r'@@CODEBLOCK(\d+)@@', expand, body)

    title = os.path.splitext(os.path.basename(md_path))[0]
    page = HTML_DOC.format(title=html.escape(title), css=CSS, body=body)

    out_dir = os.path.dirname(os.path.abspath(md_path))
    tmp_html = os.path.join(out_dir, '.md2pdf_tmp.html')
    with open(tmp_html, 'w', encoding='utf-8') as fh:
        fh.write(page)

    try:
        subprocess.run([CHROME, '--headless=new', '--disable-gpu', '--no-sandbox',
                        '--no-pdf-header-footer', '--virtual-time-budget=15000',
                        '--print-to-pdf=' + os.path.abspath(pdf_path),
                        'file://' + tmp_html],
                       check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    finally:
        os.unlink(tmp_html)
    print('wrote', pdf_path)


if __name__ == '__main__':
    convert(sys.argv[1], sys.argv[2])
