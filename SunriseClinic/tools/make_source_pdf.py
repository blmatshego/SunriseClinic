import os
import textwrap

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, Preformatted, SimpleDocTemplate, Spacer
from reportlab.lib.styles import ParagraphStyle

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXTS = (".py", ".js", ".css", ".html", ".txt", ".md")
SKIP = {"__pycache__", ".git", "docs", ".pytest_cache"}

styles = getSampleStyleSheet()
code = ParagraphStyle("code", fontName="Courier", fontSize=6.5, leading=7.6)
story = []
for folder, dirs, files in os.walk(ROOT):
    dirs[:] = sorted(d for d in dirs if d not in SKIP)
    for name in sorted(files):
        if name.endswith(EXTS):
            path = os.path.join(folder, name)
            story += [Paragraph(os.path.relpath(path, ROOT).replace(os.sep, "/"), styles["Heading3"])]
            text = open(path, encoding="utf-8").read().replace("\t", "    ")
            lines = [seg for line in text.splitlines() for seg in (textwrap.wrap(line, 125, replace_whitespace=False, drop_whitespace=False) or [""])]
            story += [Preformatted("\n".join(lines), code), Spacer(1, 14)]
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
SimpleDocTemplate(os.path.join(ROOT, "docs", "source_code.pdf"), pagesize=A4,
                  leftMargin=36, rightMargin=36, topMargin=36, bottomMargin=36).build(story)
print("Created docs/source_code.pdf")
