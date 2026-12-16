"""Check built resumes against the facts file.

    python check_resume.py resume.json --out out [--version frontend] [--previews folder]

Reads the text back out of each PDF, as an applicant tracking system would, and reports
missing text, page count and nearly empty last pages. Saves a picture of every page.
Exits with 1 if something needs fixing.
"""
import argparse
import re
import sys
from pathlib import Path

from build_resume import jobs, load, stem, to_plain


def squash(s):
    """Letters and digits only, so line breaks and hyphenation don't matter."""
    return re.sub(r"[\W_]+", "", s).lower()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json")
    ap.add_argument("--out", default="out")
    ap.add_argument("--version", action="append", help="check only this version; may be repeated")
    ap.add_argument("--previews")
    ap.add_argument("--max-pages", type=int, default=2)
    a = ap.parse_args()
    try:
        import pymupdf
    except ImportError:
        sys.exit("Needs pymupdf: pip install pymupdf")
    d, out = load(a.json), Path(a.out)
    previews = Path(a.previews) if a.previews else out / "previews"
    previews.mkdir(parents=True, exist_ok=True)
    unknown = [s for s in a.version or [] if s not in d["versions"]]
    if unknown:
        sys.exit(f'No such version: {", ".join(unknown)}. Available: {", ".join(d["versions"])}')
    failed = False

    for group in ("bullets", "projects"):
        for k, x in d.get(group, {}).items():
            if not x.get("source"):
                print(f"NO SOURCE  {group}.{k}: where does this come from?")

    for slug in a.version or d["versions"]:
        v = d["versions"][slug]
        want = [d["name"], d["contact"]["email"], v["headline"], to_plain(v["summary"])]
        for e, roles in jobs(d, v):
            want.append(e["company"])
            for title, dates, bullets in roles:
                want += [title, dates] + [to_plain(b["text"]) for b in bullets]
        want += [to_plain(d["projects"][k]["text"]) for k in v.get("projects", [])]
        want += [to_plain(d["skills"][k]["items"]) for k in v.get("skills", [])]
        for look in ("ATS", "Designed"):
            pdf = out / f"{stem(d, slug)}_{look}.pdf"
            if not pdf.exists():
                print(f"MISSING    {pdf.name}: build it first")
                failed = True
                continue
            doc = pymupdf.open(pdf)
            # A sentence can cross a page, so compare against the whole document.
            text = squash("".join(p.get_text() for p in doc))
            lost = [w for w in want if squash(w) not in text]
            last = doc[-1]
            fill = round(max((b[3] for b in last.get_text("blocks")), default=0) / last.rect.height * 100)
            notes = [f'not readable in the PDF: "{w[:70]}"' for w in lost]
            if len(doc) > a.max_pages:
                notes.append(f"{len(doc)} pages, the limit is {a.max_pages}")
            if len(doc) > 1 and fill < 25:
                notes.append(f"last page is only {fill}% full; cut a little to lose it")
            print(f'{"FIX" if notes else "OK":10} {pdf.name}: {len(doc)} page(s), last page {fill}% full')
            for n in notes:
                print(f"           - {n}")
            failed = failed or bool(notes)
            for i, p in enumerate(doc):
                p.get_pixmap(dpi=80).save(previews / f"{pdf.stem}-{i + 1}.png")
    print("page pictures are in", previews)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="replace")  # some Windows consoles cannot print every character
    main()
