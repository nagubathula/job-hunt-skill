"""Build resumes from one JSON file of facts.

    python build_resume.py resume.json --out out [--version frontend] [--no-pdf]

For each entry in "versions" this writes:
    <Name>_<Version>_ATS.html / .docx / .pdf    single column, for application forms
    <Name>_<Version>_Designed.html / .pdf       for sending to a person
Text fields may use **bold** and [text](https://link).
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from html import escape
from pathlib import Path

INLINE = re.compile(r"\*\*(.+?)\*\*|\[([^\]]+)\]\(((?:https?://|mailto:)[^)\s]+)\)")


def to_html(text):
    """Escape text, then turn **bold** and [text](url) into tags."""
    out, pos = [], 0
    for m in INLINE.finditer(text):
        out.append(escape(text[pos:m.start()]))
        if m.group(1):
            out.append(f"<b>{to_html(m.group(1))}</b>")
        else:
            out.append(f'<a href="{escape(m.group(3))}">{escape(m.group(2))}</a>')
        pos = m.end()
    return "".join(out) + escape(text[pos:])


def to_plain(text):
    return INLINE.sub(lambda m: to_plain(m.group(1)) if m.group(1) else m.group(2), text)


def short_url(url):
    return re.sub(r"^https?://(www\.)?", "", url).rstrip("/")


# ------------------------------------------------------------------ data

def load(path):
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON: {e}")
    problems = validate(data)
    if problems:
        sys.exit("Fix these in the JSON first:\n  - " + "\n  - ".join(problems))
    return data


def validate(d):
    bad = [f'missing "{k}"' for k in ("name", "contact", "bullets", "experience", "versions") if not d.get(k)]
    if bad:
        return bad
    bad += [f'contact is missing "{k}"' for k in ("email", "location") if not d["contact"].get(k)]
    role_keys = [r["key"] for e in d["experience"] for r in e["roles"]]
    bad += [f'role key "{k}" is used twice' for k in sorted({k for k in role_keys if role_keys.count(k) > 1})]
    for slug, v in d["versions"].items():
        bad += [f'version "{slug}" is missing "{k}"' for k in ("title", "headline", "summary", "bullets") if not v.get(k)]
        for role, keys in v.get("bullets", {}).items():
            if role not in role_keys:
                bad.append(f'version "{slug}" uses unknown role "{role}"')
            bad += [f'version "{slug}" uses unknown bullet "{k}"' for k in keys if k not in d["bullets"]]
        for group in ("projects", "skills"):
            bad += [f'version "{slug}" uses unknown {group} key "{k}"' for k in v.get(group, []) if k not in d.get(group, {})]
    return bad


def jobs(d, v):
    """Companies with at least one bullet in this version."""
    for e in d["experience"]:
        roles = [(r["title"], r.get("dates") or e["dates"], [d["bullets"][k] for k in v["bullets"].get(r["key"], [])])
                 for r in e["roles"]]
        roles = [r for r in roles if r[2]]
        if roles:
            yield e, roles


def contact_bits(d):
    c = d["contact"]
    first = [c["location"], c["email"], c.get("phone")]
    return [x for x in first if x], [(l.get("text") or short_url(l["url"]), l["url"]) for l in c.get("links", [])]


# ------------------------------------------------------------------ HTML

FONT = 'Inter, Arial, "Liberation Sans", Helvetica, sans-serif'
BASE = f"""
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: {FONT}; font-variant-ligatures: none; font-size: 9.4pt; line-height: 1.4; color: #111; }}
  a {{ color: inherit; text-decoration: none; }}
  b {{ font-weight: 700; }}
  h2 {{ break-after: avoid; }}
  .job {{ break-inside: avoid; }}
"""
ATS_CSS = "@page { size: A4; margin: 12mm 15mm; }" + BASE + """
  h1 { font-size: 19pt; line-height: 1.15; }
  .headline { font-size: 10.6pt; margin-top: 0.6mm; }
  .contact { margin-top: 1mm; }
  h2 { font-size: 10.4pt; text-transform: uppercase; letter-spacing: 0.04em; margin: 4mm 0 1.5mm;
       padding-bottom: 0.6mm; border-bottom: 0.7pt solid #111; }
  .job { margin-bottom: 2.2mm; }
  .job-line { font-weight: 700; }
  .job-line span { font-weight: 400; }
  ul { margin: 0.6mm 0 0 4.6mm; }
  li, .skill { margin-bottom: 0.6mm; }
"""


def designed_css(accent):
    return "@page { size: A4; margin: 12mm 14mm; }" + BASE + """
  main a { color: ACCENT; }
  header { display: flex; justify-content: space-between; align-items: flex-end; gap: 8mm;
           padding-bottom: 4mm; border-bottom: 1.6pt solid #16161c; }
  h1 { font-size: 25pt; letter-spacing: -0.03em; line-height: 1; }
  .headline { margin-top: 2mm; font-size: 10.6pt; font-weight: 600; color: ACCENT; }
  .contact { text-align: right; font-size: 8.2pt; line-height: 1.55; white-space: nowrap; }
  .summary { margin-top: 3.4mm; font-size: 9.8pt; line-height: 1.48; }
  .stats { display: flex; gap: 4mm; margin-top: 4mm; }
  .stat { flex: 1; border-top: 0.8pt solid #d6d6de; padding-top: 1.8mm; }
  .stat .n { font-size: 16pt; font-weight: 700; color: ACCENT; line-height: 1.1; }
  .stat .l { font-size: 8pt; color: #55555f; }
  h2 { font-size: 11pt; margin: 4.8mm 0 1.8mm; }
  .job { margin-bottom: 2.6mm; }
  .row { display: flex; justify-content: space-between; gap: 6mm; }
  .company { font-size: 10.2pt; font-weight: 700; }
  .meta { font-size: 8.4pt; color: #66666f; white-space: nowrap; }
  .title { font-weight: 600; color: #3a3a44; }
  ul { margin: 0.8mm 0 1mm 4mm; }
  li { margin-bottom: 0.5mm; }
  li::marker { color: ACCENT; }
  .two { display: grid; grid-template-columns: 1fr 1fr; gap: 3mm 8mm; }
  .two > div { break-inside: avoid; }
  .proj .stack { font-size: 8.2pt; color: #66666f; }
  .skill { margin-bottom: 1.2mm; }
""".replace("ACCENT", accent)


def page(d, v, css, body):
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{escape(d["name"])} - '
            f'{escape(v["title"])} - Resume</title><style>{css}</style></head><body>\n{body}\n</body></html>')


def bullet_items(bullets):
    return "".join(f'<li><b>{escape(b["label"])}:</b> {to_html(b["text"])}</li>' for b in bullets)


def skills_html(d, v):
    return "".join(f'<p class="skill"><b>{escape(d["skills"][k]["label"])}:</b> {to_html(d["skills"][k]["items"])}</p>'
                   for k in v.get("skills", []))


def education_lines(d):
    for e in d.get("education", []):
        rest = ", ".join(x for x in (e.get("school"), e.get("detail"), str(e.get("year") or "")) if x)
        yield e["degree"], rest


def ats_html(d, v):
    first, links = contact_bits(d)
    p = [f'<h1>{escape(d["name"])}</h1><p class="headline">{escape(v["headline"])}</p>',
         f'<p class="contact">{escape(" | ".join(first))}</p>']
    if links:
        p.append('<p class="contact">' + " | ".join(f'<a href="{escape(u)}">{escape(t)}</a>' for t, u in links) + "</p>")
    p.append(f'<h2>Summary</h2><p>{to_html(v["summary"])}</p>')
    if v.get("skills"):
        p.append("<h2>Skills</h2>" + skills_html(d, v))
    p.append("<h2>Experience</h2>")
    for e, roles in jobs(d, v):
        for title, dates, bullets in roles:
            where = " | ".join(x for x in (e["company"], e.get("where"), dates) if x)
            p.append(f'<div class="job"><p class="job-line">{escape(title)} <span>| {escape(where)}</span></p>'
                     f"<ul>{bullet_items(bullets)}</ul></div>")
    if v.get("projects"):
        p.append("<h2>Projects</h2>")
        for k in v["projects"]:
            x = d["projects"][k]
            tail = " | ".join(t for t in (x.get("stack"), short_url(x["url"]) if x.get("url") else None) if t)
            p.append(f'<div class="job"><p class="job-line">{escape(x["name"])} <span>| {escape(tail)}</span></p>'
                     f'<ul><li>{to_html(x["text"])}</li></ul></div>')
    if d.get("education"):
        p.append("<h2>Education</h2>" + "".join(f"<p><b>{escape(a)}</b>, {escape(b)}</p>" for a, b in education_lines(d)))
    if d.get("achievements"):
        p.append("<h2>Achievements</h2><ul>" + "".join(f"<li>{to_html(a)}</li>" for a in d["achievements"]) + "</ul>")
    return page(d, v, ATS_CSS, "\n".join(p))


def designed_html(d, v):
    accent = d.get("theme", {}).get("accent", "#2451c7")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", accent):
        sys.exit('theme.accent must look like "#2451c7"')
    first, links = contact_bits(d)
    contact = "<br>".join([escape(x) for x in first] + [f'<a href="{escape(u)}">{escape(t)}</a>' for t, u in links])
    p = [f'<header><div><h1>{escape(d["name"])}</h1><p class="headline">{escape(v["headline"])}</p></div>'
         f'<p class="contact">{contact}</p></header><p class="summary">{to_html(v["summary"])}</p>']
    if v.get("stats"):
        p.append('<div class="stats">' + "".join(
            f'<div class="stat"><p class="n">{escape(s["number"])}</p><p class="l">{escape(s["label"])}</p></div>'
            for s in v["stats"]) + "</div>")
    p.append("<main><h2>Experience</h2>")
    for e, roles in jobs(d, v):
        span = roles[0][1] if len(roles) == 1 else e["dates"]
        meta = ", ".join(x for x in (e.get("where"), span) if x)
        p.append(f'<div class="job"><div class="row"><p class="company">{escape(e["company"])}</p><p class="meta">{escape(meta)}</p></div>')
        for title, dates, bullets in roles:
            right = f'<p class="meta">{escape(dates)}</p>' if len(roles) > 1 else ""
            p.append(f'<div class="row"><p class="title">{escape(title)}</p>{right}</div><ul>{bullet_items(bullets)}</ul>')
        p.append("</div>")
    if v.get("projects"):
        p.append('<h2>Projects</h2><div class="two">')
        for k in v["projects"]:
            x = d["projects"][k]
            name = f'<a href="{escape(x["url"])}">{escape(x["name"])}</a>' if x.get("url") else escape(x["name"])
            p.append(f'<div class="proj"><p><b>{name}</b></p><p class="stack">{escape(x.get("stack", ""))}</p><p>{to_html(x["text"])}</p></div>')
        p.append("</div>")
    left = "<h2>Skills</h2>" + skills_html(d, v) if v.get("skills") else ""
    right = ""
    if d.get("education"):
        right += "<h2>Education</h2>" + "".join(f"<p><b>{escape(a)}</b><br>{escape(b)}</p>" for a, b in education_lines(d))
    if d.get("achievements"):
        right += "<h2>Achievements</h2><ul>" + "".join(f"<li>{to_html(a)}</li>" for a in d["achievements"]) + "</ul>"
    if left or right:
        p.append('<div class="two">' + "".join(f"<div>{x}</div>" for x in (left, right) if x) + "</div>")
    p.append("</main>")
    return page(d, v, designed_css(accent), "\n".join(p))


# ------------------------------------------------------------------ Word

def ats_docx(d, v, path):
    from docx import Document
    from docx.shared import Mm, Pt, RGBColor

    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = sec.right_margin = Mm(16)
    sec.top_margin = sec.bottom_margin = Mm(13)
    for style, size, before in (("Normal", 10, 0), ("Title", 18, 0), ("Heading 1", 11, 9)):
        s = doc.styles[style]
        s.font.name, s.font.size, s.font.color.rgb = "Arial", Pt(size), RGBColor(0x11, 0x11, 0x11)
        # Built-in headings point at a theme font, which would win over Arial.
        fonts = s.element.get_or_add_rPr().get_or_add_rFonts()
        for a in [a for a in fonts.attrib if a.endswith("Theme")]:
            del fonts.attrib[a]
        s.paragraph_format.space_before, s.paragraph_format.space_after = Pt(before), Pt(2)
    doc.styles["Title"].font.bold = True

    def rich(par, text, bold=False):
        pos = 0
        for m in INLINE.finditer(text):
            if m.start() > pos:
                par.add_run(text[pos:m.start()]).bold = bold
            if m.group(1):
                rich(par, m.group(1), True)
            else:
                par.add_run(m.group(2)).bold = bold
            pos = m.end()
        if pos < len(text):
            par.add_run(text[pos:]).bold = bold
        return par

    def line(text, before=0, style=None):
        par = rich(doc.add_paragraph(style=style), text)
        par.paragraph_format.space_before, par.paragraph_format.space_after = Pt(before), Pt(2)
        return par

    def head(left, right):
        par = line("", before=4)
        par.add_run(left).bold = True
        par.add_run(f" | {right}" if right else "")
        par.paragraph_format.keep_with_next = True

    first, links = contact_bits(d)
    doc.add_paragraph(d["name"], style="Title")
    line(v["headline"])
    line(" | ".join(first))
    if links:
        line(" | ".join(t for t, _ in links))
    doc.add_heading("Summary", 1)
    line(v["summary"])
    if v.get("skills"):
        doc.add_heading("Skills", 1)
        for k in v["skills"]:
            line(f'**{d["skills"][k]["label"]}:** {d["skills"][k]["items"]}')
    doc.add_heading("Experience", 1)
    for e, roles in jobs(d, v):
        for title, dates, bullets in roles:
            head(title, " | ".join(x for x in (e["company"], e.get("where"), dates) if x))
            for b in bullets:
                line(f'**{b["label"]}:** {b["text"]}', style="List Bullet")
    if v.get("projects"):
        doc.add_heading("Projects", 1)
        for k in v["projects"]:
            x = d["projects"][k]
            head(x["name"], " | ".join(t for t in (x.get("stack"), short_url(x["url"]) if x.get("url") else None) if t))
            line(x["text"], style="List Bullet")
    if d.get("education"):
        doc.add_heading("Education", 1)
        for a, b in education_lines(d):
            line(f"**{a}**, {b}")
    if d.get("achievements"):
        doc.add_heading("Achievements", 1)
        for a in d["achievements"]:
            line(a, style="List Bullet")
    doc.core_properties.author = d["name"]
    doc.core_properties.title = f'{d["name"]} - {v["title"]} - Resume'
    doc.save(path)


# ------------------------------------------------------------------ PDF

def find_browser():
    if os.environ.get("CHROME_PATH"):
        return os.environ["CHROME_PATH"]
    roots = [os.environ.get(k) for k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
    paths = [Path(r) / p for r in roots if r for p in
             ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    paths += [Path(f"/Applications/{a}.app/Contents/MacOS/{a}") for a in ("Google Chrome", "Microsoft Edge", "Chromium")]
    for p in paths:
        if p.exists():
            return str(p)
    for name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"):
        if shutil.which(name):
            return shutil.which(name)
    return None


def to_pdf(browser, html):
    pdf = html.with_suffix(".pdf")
    pdf.unlink(missing_ok=True)
    with tempfile.TemporaryDirectory(prefix="resume-", ignore_cleanup_errors=True) as profile:
        subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-pdf-header-footer",
                        f"--user-data-dir={profile}", f"--print-to-pdf={pdf}", html.as_uri()],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=90)
        for _ in range(20):  # on Windows the launcher can return before the file is written
            if pdf.exists() and pdf.stat().st_size:
                return pdf
            time.sleep(0.5)
    sys.exit(f"The browser did not produce {pdf.name}. Set CHROME_PATH to a working Chrome, Edge or Chromium.")


def stem(d, slug):
    safe = lambda s: re.sub(r"[^\w-]+", "_", s).strip("_")
    return f'{safe(d["name"])}_{safe(slug)}'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json")
    ap.add_argument("--out", default="out")
    ap.add_argument("--version", action="append", help="build only this version; may be repeated")
    ap.add_argument("--no-pdf", action="store_true")
    a = ap.parse_args()
    d = load(a.json)
    unknown = [s for s in a.version or [] if s not in d["versions"]]
    if unknown:
        sys.exit(f'No such version: {", ".join(unknown)}. Available: {", ".join(d["versions"])}')
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    browser = None if a.no_pdf else find_browser()
    if not a.no_pdf and not browser:
        print("No Chrome, Edge or Chromium found, so no PDFs. Install one or set CHROME_PATH.")
    for slug in a.version or d["versions"]:
        v, base = d["versions"][slug], stem(d, slug)
        pages = [out / f"{base}_ATS.html", out / f"{base}_Designed.html"]
        pages[0].write_text(ats_html(d, v), encoding="utf-8")
        pages[1].write_text(designed_html(d, v), encoding="utf-8")
        try:
            ats_docx(d, v, out / f"{base}_ATS.docx")
        except ImportError:
            print("python-docx is not installed, so no Word file: pip install python-docx")
        if browser:
            for p in pages:
                to_pdf(browser, p)
        print("built", base)
    print("files are in", out)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # some Windows consoles cannot print every character
    main()
