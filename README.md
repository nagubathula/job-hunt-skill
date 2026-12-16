# Job Hunt: a skill for Claude

Give Claude your facts once. It builds a resume for each kind of role, finds jobs that fit, applies with your approval, and keeps a log of what was really sent.

| For application forms (ATS) | For sending to a person |
|---|---|
| ![Plain one-column resume for a made-up person](docs/example-ats.png) | ![Designed resume for the same made-up person](docs/example-designed.png) |

Both come from the same file of facts. The person in them is made up.

## What it does

- **Resumes:** ATS PDF, Word and a designed PDF for each role, all built from one file. A checker reads the PDF back to confirm nothing is missing.
- **Tailoring:** matches your resume to a posting and tells you what you don't have, instead of inventing it.
- **Finding jobs:** reads the full posting, not just the title, and says why a job fits or doesn't.
- **Applying:** fills in forms from your saved answers, on LinkedIn, Naukri, Y Combinator and company career pages.
- **Tracking:** counts a job as sent only when the site shows it as applied.

## Install

### Claude Code

```bash
git clone https://github.com/nagubathula/job-hunt-skill.git
```

Then copy the `skills/job-hunt` folder into your skills folder.

Mac or Linux:

```bash
mkdir -p ~/.claude/skills && cp -r job-hunt-skill/skills/job-hunt ~/.claude/skills/
```

Windows PowerShell:

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null; Copy-Item -Recurse -Force job-hunt-skill\skills\job-hunt "$HOME\.claude\skills\"
```

Start a new session so Claude picks it up.

### Claude app

Download this repository, make a zip of the `skills/job-hunt` folder, and upload it where you manage skills in Claude's settings.

### What you need

- Python 3.10 or newer. Claude installs two small packages from `scripts/requirements.txt`.
- Chrome, Edge or Chromium, to make the PDFs.
- For applying: a browser Claude can control, such as the Claude in Chrome extension. Resumes and job research work without it.

## How to use

Just ask. Claude picks the skill up by itself, or you can type `/job-hunt` in Claude Code.

**1. Make your resume**

> Here's my old resume and my portfolio link. Make me one for frontend roles and one for full-stack.

Claude collects your facts, asks about anything that doesn't add up, and builds the files.

**2. Tailor it to one job**

> Tailor my resume for this job: [link or pasted description]. What am I missing?

**3. Find jobs**

> Find 15 React jobs I'd actually get. Remote or Pune, at least 10 LPA.

You get a shortlist with the reasons, plus what was skipped and why.

**4. Apply**

> Apply to the first ten.

You sign in to the site yourself. Claude compares your site profile with your resume first, because employers see both, then applies to one job at a time.

**5. Check where things stand**

> What have I applied to this week, and what do I still need to do?

## Your files

Claude keeps your data in a folder called `job-hunt-data` in the folder you're working in:

| File | What's in it |
|---|---|
| `resume.json` | Your facts, and which ones each version shows |
| `answers.md` | Salary, notice period, years per skill, things never to claim |
| `applications.md` | What was sent, with the answers given |
| `out/` | Your resumes |

**Keep this folder private.** It holds your phone number, salary and job history. Don't commit it to a public repository.

## Build a resume without Claude

```bash
cd skills/job-hunt
pip install -r scripts/requirements.txt
python scripts/build_resume.py assets/resume.example.json --out out
python scripts/check_resume.py assets/resume.example.json --out out
```

Copy `assets/resume.example.json` and put your own facts in. Useful options: `--version Frontend_Engineer` builds one version, and `--no-pdf` skips the browser. If your browser isn't found, set `CHROME_PATH` to it.

## What it won't do

- Make up experience, numbers or skills.
- Type your passwords or one-time codes.
- Get around CAPTCHAs or daily limits.
- Apply outside what you agreed to.

## Good to know

- You are responsible for what is sent in your name. Read the log, and correct anything that's off.
- Job sites have their own rules about automated activity, and some restrict it. Check the rules of the sites you use. You can always have Claude prepare everything and press Submit yourself.
- Sites change, so the notes in `references/sites.md` can go out of date. Fixes are welcome.

## What's inside

```
skills/job-hunt/
  SKILL.md                      how Claude runs the whole thing
  references/resume.md          writing and tailoring resumes
  references/finding-jobs.md    searching and judging fit
  references/applying.md        forms, common questions, confirming
  references/sites.md           LinkedIn, Naukri, Y Combinator, career pages
  scripts/build_resume.py       facts to PDF and Word
  scripts/check_resume.py       reads the PDFs back and checks them
  assets/                       made-up examples to copy
```

## License

[MIT](LICENSE)
