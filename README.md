# job-hunt

A job search helper that runs as a skill in your assistant app. Give it your resume. It makes a private page for you, finds jobs, prepares your papers and keeps track of everything.

- It works for any person and any country.
- This package has nobody's personal data in it.

## What it does

- **Finds jobs** on job boards and company sites, and scores how well each one fits you.
- **Reads the live job lists of hundreds of companies in one go** (Ashby, Greenhouse, Lever, SmartRecruiters), when you allow those four sites in your settings.
- **Shows deadlines** from the job posting, and which jobs close soon.
- **Makes a kit for each job:** a one-page resume, a one-page letter and notes.
- **Writes answers** for application forms, in your own voice: from your own words and real decisions. Send a screenshot of the question.
- **Writes a short text about you** that sounds natural, and remembers how you like it.
- **Finds people to contact** (founder, team lead, recruiter) and their work email.
- **Watches your email** for tests, interviews and offers, if you turn that on.
- **Takes closed jobs off your list**, if you turn that on.
- **Tracks** what you applied to, when, and what comes next.
- **Helps with projects:** your portfolio, and which project to show for which job.

## What it never does

- It never applies for you. You press submit.
- It never sends an email without your yes, unless you set that up yourself.
- It never sends anything on LinkedIn.
- It never makes anything public without your yes.
- It never invents a skill, a number, a date or a job.
- It never asks for your password.
- It never starts an automatic task until you say yes to that task by name.

## Start

It takes about 10 minutes.

1. Zip this folder, name the file `job-hunt.skill`, and add it to your assistant app as a skill.
   - The page and the automatic tasks need an app that can host pages and run scheduled tasks. `SKILL.md` says which.
2. Type `/job-hunt setup` and attach your resume.
3. Answer a few questions: your links, country, roles, right to work, and how often to search.
4. Open your page. Press **Download resume** on one job to see that it works.

**Optional connections**, in the app under Connectors. Type `/job-hunt connect` to test them.

| Connect | To get |
|---|---|
| Gmail | Email drafts, and the check for tests and interviews |
| Google Drive | Copies of your resumes and letters |
| Google Sheets | Your contact and email lists |
| Apollo.io | Work emails (uses your Apollo credits) |
| GitHub | Your portfolio site |

## Your page

The page has seven sections. Press a name at the top to open it.

| Section | What is in it |
|---|---|
| Today | Tests, interviews and offers that need you, jobs that close soon, your numbers, and what waits on you |
| Jobs | Every job with its fit, gaps, link, resume, letter and people |
| LinkedIn | People to write to today, with a ready note |
| Messages | Every ready text in one place, and messages you save yourself |
| Emails | Your drafts and your email list |
| Answers and profile | Saved answers, resume link, profile text |
| Commands and log | All commands, the search log, and the full backup |

**Filters in Jobs**

- **Where from:** all, without YC, YC only, Amazon, company sites, job boards.
- **Place, resume match, day found.**
- **Show only:** closes within 7 days, has a deadline, rolling, no warnings, people left to contact, saved answers, and more.
- Press **Clear filters** to see everything again.

**LinkedIn, one person at a time**

1. Press **Copy note and open profile**.
2. On LinkedIn, press Connect, paste the note and send.
3. Back on the page, press **Sent**.
4. If they accept, press **Accepted**. The page gives you a follow-up message to copy.

- You get 10 people a day. To change it, type `/job-hunt linkedin per day 5`.
- You always press send yourself. LinkedIn bans tools that send for you, and you could lose your account.

**Good to know**

- Many postings have no deadline. The job then says so. Do not wait on those.
- The day ends by the employer's clock, so apply a day early.
- After you apply, press **Mark as applied**.
- When you finish a test, press **I finished it**. If that was a mistake, press **Not finished yet**.

What the job status means:

| Status | Meaning |
|---|---|
| New | Found, no resume yet |
| Kit ready | Resume and letter are ready |
| Applied | You applied |
| Interviewing, Offer, Rejected | What happened next |
| Skipped | You chose not to apply |
| Closed | The job is gone |

A job with a low resume match (under 75%, you can change it) is hidden, not deleted.

### The ATS score

Every time a resume is made, an ATS reviewer reads the finished PDF the way hiring software does and gives one exact score out of 100:

| Part | Points | What it checks |
|---|---|---|
| Reads cleanly | 20 | 1 page, clean text, normal headings, your email and phone, every job title and date |
| Skill words | 40 | How many of the posting's skill words are on the page |
| Requirements | 30 | How many of the posting's requirements your points prove |
| Job title | 10 | The words of the job title in your summary or titles |

- The same resume and the same posting always give the same score.
- It lists words you have but did not write, so they can be added. Words you do not have are never added.
- It is this skill's own test. Companies do not publish the score of their software, so read it as a guide.

## Commands you will use most

Type `/job-hunt` and then:

| You want to | Type |
|---|---|
| See every step and what is on | `steps` |
| Find new jobs now | `search` |
| See all jobs at one company | `company <name>` |
| Prepare one job | `apply <job>` or paste the posting |
| Get the ATS score of a resume | `ats <job>` |
| Get one resume for every role at a company | `resume for <company>` |
| Make a full 2-page CV | `resume cv` |
| Get the resume you used before | `resume older` |
| Answer a form | `answers <job>` and a screenshot |
| Make answers sound like you | `voice` and `answers fix <job>` |
| Get a short text about yourself | `about`, or `about <job>` |
| Ask someone for a referral | `about referral <job>` |
| Get a message for a job, with its link and ID on top | `about message <job>` |
| Correct that text and keep your style | `about fix <what is wrong>` |
| Check which jobs are still open | `verify all` |
| Look for tests, interviews and rejections in email, with a ready reply when one is needed | `inbox` |
| See what waits on you | `status` |
| See which jobs close soon | `deadlines` |
| Connect Jack & Jill and see which of its roles fit | `jack` |
| Find people at a company | `people <company>` |
| Write email drafts | `outreach 5` |
| Add a new fact about you | `context add <fact>` |
| Correct a fact everywhere | `fact <what is wrong> -> <right value>` |
| Keep a resume as it is | `lock <job>` |
| Add a country | `countries add <country>` |
| See, start or stop tasks | `schedule` |

You can also just ask in your own words. All commands are in `references/commands.md`.

## Automatic tasks

All are off until you say yes to each one. Type `/job-hunt schedule`.

| Task | What it does | Good to know |
|---|---|---|
| Job search | Finds new jobs | One for each country |
| Kit builder | Makes the resumes and letters | One for each country |
| Contact emails | Finds people for new jobs | Uses Apollo credits |
| Inbox check | Finds tests, interviews and offers. Marks a test as done when the "thank you for completing" email comes. Marks a job as applied when the company confirms it, and as rejected when the company clearly says no. Writes the reply for every email that needs an answer, ready to copy | Only reads your email |
| Closed-job check | Opens every job each day and takes the closed ones off the list | Your computer must be on, with the desktop app open |
| Emails | Prepares emails. Sends them only if you allowed that | You choose the days and times |

- Each run uses your app plan.
- To stop one: `/job-hunt schedule stop <task>`.
- To stop all: `/job-hunt schedule stop all`.

## Emails

- Each email is written for one person, with the right resume.
- Pick how they leave:
  - you say yes to each one (the normal way)
  - you press send yourself in Gmail
  - they leave on a schedule, only if you ask for it
- Write STOP in the email sheet to hold one back.

## Countries

- No country: one general page.
- One country: one page with its name.
- Two or more countries: one page for each.
- You can add a country later. Nothing is lost.

## Move to another account

1. Old account: open each page on a computer, press **Make full backup** and save every part.
2. New account: add this skill and connect the same apps.
3. Attach all backup files and type `/job-hunt restore`.
4. Say yes to each automatic task you want there.

Your backup has your personal data. Keep it private.

## If something is wrong

- **No new jobs:** type `schedule` to see the last run. Your plan's usage may be used up.
- **A job is closed but still listed:** type `verify all`.
- **A test is done but still shown:** press **I finished it**.
- **A fact is wrong:** type `context` and say what to change.
- **A connection fails:** type `connect`. It says where to fix it.
- **Always open the job link before you apply.** Pages can close at any time.

## What it needs

- An app that can host pages, for your page.
- A plan with scheduled tasks, for the automatic part.
- To make PDFs on your own computer: TeX Live (`xelatex` and `pdflatex`), poppler and `pip install pypdf`. In the app they are there already.
- Your name in Latin letters on the resume.

## What is in this package

| File or folder | What it is |
|---|---|
| `README.md` | This page |
| `SKILL.md` | The main rules the skill follows |
| `references/` | Steps for setup, search, kits, emails and moving |
| `scripts/` | Small programs that make PDFs, check kits and set things up |
| `assets/` | The page and the resume layout |

## Tests

`python3 -m pytest -q tests` sets up a made-up person, checks the result, prints every automatic task, and looks for personal data in the files.
