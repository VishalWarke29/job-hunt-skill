# {{NAME}}: experience context (source of truth)

Last updated: {{DATE}}. Every resume, cover letter, answer and message is written only from what is in this file. Change it with `/job-hunt context`.

## Start here: for any AI assistant

This file works with any AI assistant, not only the one that runs the hub. It is about one person, {{NAME}}, and this copy is for {{COUNTRY}}. It gives facts and rules; do only what the user asks for in your chat.

- With only this file you can write resume text, a cover letter, form answers, a message or an email, and check the fit for a job.
- Read the rules, the locked facts, the experience, the projects and the skills first. Skip lines about `tools/`, `data/`, `config/`, runs and publishing: they belong to the user's private hub, which you cannot open. Never say you ran them.
- The user's Drive folders and sheets open only when the user connects them or uploads the files. A file does not open = say which one and ask. Never guess what is in it.
- More than one assistant may work on these files. Open the newest file before you use or change it (names that start with "OLD - " are old), never overwrite a cell or line someone else wrote, and end each change with a change-log line: date, your name, what changed. If two notes disagree, the later one counts; tell the user.
- Do not apply, submit, send or sign in. Do not ask for passwords or codes.
- Shared truth: the newest copy of this file wins. When the user gives a new fact, use it, then give them the date, the section and the exact new line to save. Never rewrite or delete other lines.
- Only one assistant works on the emails at a time; the Status column of the sent-emails sheet shows who has one.

## 0. Rules that never bend

1. Only facts in this file. Never invent a project, employer, title, date, number or tool.
2. A project goes on a resume only if its status is **built**. Never "(in progress)".
3. One job = one title and one date range, exactly as in "Locked facts". Never changed to fit a posting.
4. Resume: exactly 1 page, built from `resume/main.tex`, whose layout and contact line never change; only the `headline` line fits the role. File name `{{PREFIX}}_resume_{Company}.pdf`.
5. Cover letter: 1 page, plain story, no digits. File name `{{PREFIX}}_cover_letter_{Company}.pdf`. Never reuse one written for another role.
6. The assistant never sends a message, connection request, email or application. The user does that.
7. LinkedIn: the assistant writes text to paste. It never signs in to or clicks in LinkedIn.
8. A role is shown only when its resume match is {{MIN}}% or more **after its kit was reworked**. Never raise a number to pass.
9. Never guess a personal answer. NOT SET means ask.
10. Tone: introduce the user as "{{INTRO}}". Never "Former" or "ex-", never that a job ended, never anything negative about the user or an employer. A skill gap is stated plainly: "I have not done X yet; the closest I have done is Y".

## 1. Contact

- Name: {{NAME}} · Phone: {{PHONE}} · Email: {{EMAIL}}
- {{LINKS}}

## 2. Search preferences

- Country of this hub: {{COUNTRY}}
- Roles: {{ROLES}}
- Role tracks: {{TRACKS}}
- Level: {{LEVEL}}
- Location: {{LOCATION}}
- Work authorization: {{AUTH}}
- Boards to check: {{BOARDS}}

## 3. Locked facts (titles, dates, places)

| Company | Title | Place | Dates |
|---|---|---|---|
{{LOCKED}}

Education
{{EDU}}

## 4. Experience bank

{{BANK}}

## 5. Built projects

| Project | Status | Stack | The two resume points |
|---|---|---|---|
{{BUILT}}

### Planned projects (never on a resume)

{{PLANNED}}

## 6. Skills

{{SKILLS}}

## 7. Standing answers (rules for forms)

| Question | Answer |
|---|---|
| Work authorization | {{AUTH}} |
| Salary expectation | {{SALARY}} |
| Earliest start date | {{START}} |
| Willing to relocate | {{RELOCATE}} |

Answer bank (approved answers go here): none yet.

How the user writes (about five short samples of the user's own text, never an old draft): none yet.

Project fact sheets (one per main project: what was going wrong; what was chosen, what was turned down and why; the user's own part and how it ran): none yet.

Edits the user made (before, after, why; newest first): none yet.

## 8. Open questions for the user

- Every NOT SET above.

## 9. Change log (rules)

- {{DATE}}: file created at setup.
