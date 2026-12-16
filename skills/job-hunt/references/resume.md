# Resumes

## 1. Collect facts with their source

Start from everything the person has: old resumes, portfolio, repositories, LinkedIn export, reviews. Put each claim in `resume.json` once, with a `source` saying where it came from ("portfolio case study", "repo README", "told me on 3 May"). The checker lists claims with no source.

When two sources disagree, ask. Common ones:

- dates that overlap or differ between documents
- titles that grew over time ("Founder" in one place, "Engineer" in another)
- client, user or revenue counts that don't match
- "led a team" where the work was shared

If you can't confirm a number, leave it out. A plain sentence beats a figure the person can't defend in an interview.

## 2. Write the bullets

Each bullet has a short bold label and one or two sentences: what was built, for whom, with what, and what changed.

> **Order tracking:** Built the live order screen in React and WebSockets for 40 warehouse staff; late dispatches fell from 12% to 5%.

- Lead with the work, not the responsibility ("Built", "Cut", "Moved", not "Responsible for").
- Name the technology inside the sentence where it was used. That is what both a search filter and an engineer look for.
- Use a number only if it has a source. Say what it measures.
- Past tense for past jobs. No "passionate", "results-driven" or "synergy".
- Keep one idea per bullet.

Write alternative bullets for the same work when roles need a different angle (one about the interface, one about the API). Both must be true.

## 3. Make a version per role

A version picks from the shared facts; it never adds new ones. For each target role, choose a headline, a three-line summary, bullet order, projects and skill groups. Put the closest match first in every list.

To tailor for one posting, copy the nearest version, then:

1. List what the posting actually requires.
2. Mark each as: shown, true but missing, or not true.
3. Add the true-but-missing ones using the posting's own wording.
4. Tell the user about the not-true ones. Don't hide them or hint at them.

Three to five versions cover most searches. More than that is hard to keep consistent.

## 4. Build two looks

- **ATS:** one column, normal headings, no icons, tables or images. Send this to application forms.
- **Designed:** same facts with more visual shape. Send this to a person by email or message.

If only one can be attached, send the ATS one.

## resume.json

`assets/resume.example.json` is a full, made-up example. Text may use `**bold**` and `[text](https://link)`.

| Key | What it is |
|---|---|
| `name`, `contact` | Name, location, email, phone, links |
| `theme.accent` | Colour for the designed version, optional |
| `bullets` | Every claim, by key: `label`, `text`, `source` |
| `experience` | Companies, each with `roles` (`key`, `title`, optional `dates`) |
| `projects`, `skills` | Same idea, by key |
| `education`, `achievements` | Shown in every version |
| `versions` | Per role: `title`, `headline`, `summary`, `bullets` (role key to bullet keys), `projects`, `skills`, optional `stats` |

A role with no bullets in a version is left out of that version. Before doing that, check it doesn't open a gap the person would rather explain.

## 5. Check

Run `check_resume.py`, then open the pages and look:

- one page under about three years of experience, two at most for most people
- no heading stranded at the bottom of a page, and no last page with only a line or two
- name, email, phone and links correct and clickable
- dates match the person's LinkedIn and other site profiles

## Cover letters

Only when asked for, or when the form gives a place for one. Under 250 words: why this company (something specific from their page), two pieces of evidence that match the role, and one honest line about any clear gap. Don't repeat the resume.
