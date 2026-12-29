# Commands

**Ask first.** Nothing here runs by itself. A command starts when the user types it or asks for it in plain words. Scheduled tasks start only after a yes to each one by name (SKILL.md, "Ask before any automation").

## Steps and their commands (`steps` shows this table)

| Step | Command | Asks for a yes before |
|---|---|---|
| See every step and what is on now | `steps` | |
| First set up | `setup` | making the page, folders, each task |
| Check the connections | `connect` | |
| Find new jobs | `search` | |
| Check every open role at one company | `company <name>` | adding roles |
| Full kit for one job | `apply <job or posting>` | |
| Only the resume, or only the letter | `resume <job>`, `cover <job>` | |
| One resume for all roles at a company | `resume for <company>` | putting it into the kits |
| Keep a resume as it is | `lock <job or resume>`, `unlock ...` | |
| Check the kits | `check`, `match`, `ats`, `verify` | |
| Answer form questions | `answers <job>` + screenshot | |
| Look for interviews, tests and offers in the email | `inbox` | |
| What waits on the user | `status` | |
| People and work emails | `people <company>`, `emails <company>` | using lookup credits |
| Email drafts | `outreach` | any sending |
| Change a fact or rule | `context` | |
| Save or rename in Drive | `drive` | sharing anything |
| Code and portfolio | `portfolio` | anything public |
| Automatic tasks | `schedule`, `schedule start <task>`, `schedule stop <task or all>`, `schedule run <task>` | every start and every run |
| Copy to another account | `backup`, `move`, `move prompt`, `restore` | each task in the new account |

Put a hub's country first when there is more than one: `/job-hunt india search`. No country = `default_country`. Say in one line which hub you use.

## Setup and connections

- **setup**: `references/setup.md`.
- **connect**: change nothing, report one line each: hub(s) found; `setup.py doctor`; Google Drive (read the saved folder id); Google Sheets (read the tab names); Apollo (credits left); Gmail (which address: newest message in `in:sent`; warn if it is not the user's address); scheduled tasks (listed? last finished entry in `runs[]`?). For anything off, say exactly where to turn it on.
- **countries** [add <country> | default <country>]: list the hubs with link, saved roles and kits ready. `add` follows "Add a country later" in setup.md.
- **steps**: show the table above in short, then what is on now (`list_triggers`): each scheduled task, its times, on or off. Change nothing.
- **schedule** [start <task> | stop <task or all> | run <task> | fix | every <hours>] (every change also goes into `config/tasks.json` of all hubs, in the same turn): with nothing: list the tasks, on or off, times, what each may use (credits), and the last finished run of each from `runs[]`. `start`, `run`, `fix` and `every`: show the task by name with what it does, how often, what it reads and changes, and what it can cost, then wait for a yes to that one. `stop`: do it at once and say what is still on. More than 3 planned runs with nothing saved = say it is broken before anything else. `fix` compares with `setup.py tasks` and creates or updates only what differs, one at a time.
  - **Model**: never fixed. The choice is `schedule_model` in `config/user.json`; the user can say "use <model> for the tasks" at any time, then change it there and on every task, one at a time. Choose a mid-size model for hourly work, because the largest ones can have their own lower limit and stop the runs without a message. If tasks start on time but save nothing, check the model and the usage limit first, then offer another model. Change it only when the user says so. After a change, wait for one run and look for its entry in `runs[]` before saying it works.
- **boards** [add | remove <board>] / **boards companies** [add | remove <company>]: change `boards_by_country` or `company_boards` in every hub's `config/user.json`. Find a company's careers link with one search; never guess it.

- **backup**: an exact copy of every hub. On each hub page, the user presses **Make full backup** near the bottom and saves every part (on a computer). First compare: `list_files` against what the button takes; name any file it would miss. If the button cannot be used, download the files and run `scripts/move.py pack`.
- **move** / **restore**: `references/move.md`. `move` is said in the old account, `restore` in the new one. `move prompt`: a short text the user can paste in the new account; keep it in Drive next to the skill file.
- **drive** [save <file> | rename <file> to <name> | list]: save or rename one of the user's files in their job folder. Give the link. Never change sharing without a yes.

## Jobs and kits

- **search**: the runbook's "Search run", now.
- **apply <job or pasted posting>**: full kit: the runbook's "Kit steps", people, notes. Say the deadline first, or that the posting gives none, then blocking conditions (sponsorship, citizenship, years, place). Save it as the runbook says ("Search run", Deadline).
- **resume** / **cover** <job>: one half of the kit. `resume for <company>`: one resume for every fitting role there, for employers that keep a single resume per person: read all its open roles first, cover what most of them ask, 1 page; say which roles it does not suit.
- **company** <name>: open the employer's own job site live and list every open role that could fit, with the match, what blocks it (citizenship, export rules, graduation date, years) and what was not read. Add a role to the hub only after a yes.
- **lock** / **unlock** <job or resume>: `lock` puts "Approved by the user on <date>: do not change or rebuild <file>." at the start of `notes` on every job that uses the file (the kit check looks for "do not change or rebuild") and one line in the context. No task and no command changes, rebuilds or replaces it until `unlock` takes both out.
- **match** [job | all]: role fit, resume match, true fit, what is held but not shown, true gaps.
- **ats** [job | all]: act as the ATS reviewer on the finished resume PDF (`tools/ats_review.py`): the exact score out of 100 with its four parts, the words the user has that are missing on the page, the words they do not have, and what is wrong with the file. Then offer the true repairs in one line; a locked resume is only scored. `apply`, `resume` and every scheduled kit run do this by themselves.
- **check** [job | all]: run `tools/kit_check.py` on the **live** files, repair, publish, run it again on the live hub. Report the counts per hub and the age of the last run.
- **verify** [all]: open the unverified roles, or all shown ones, live and close what is gone; name what could not be checked. Every day by itself: `setup.py tasks <folder> --closed` (needs the user's computer on with the desktop app open). **duplicates**: find the same job saved twice; list before changing.
- **jd <job>**: show the deadline, the saved posting and its must-haves. **deadlines** [all]: every job not applied to with a closing date, nearest first, then the rolling ones; `all` also opens the pages and looks for missing dates.
- **people <company>**: 3 to 4 people, a LinkedIn link you really saw or a search link, and a note of 200 characters or fewer each, in different words.
- **jobright**: read the user's list in a browser where they are already signed in. Never type their password. Apply on the employer's page, not there.

## Writing

- **answers <job> <questions or screenshot>**: facts only from the context. Story questions 90 to 160 words unless the form says otherwise: who used it, what the user owned, what changed. Fact questions (work authorization, sponsorship, salary, start date): the saved answer word for word; NOT SET = only the user can answer. A missing detail gets a clear [bracket], listed at the end. If the form asks for the user's own words or forbids AI, say so and give an outline. Save them on the job as `form_answers` [{q, a, type, state}]. An answer the user wants to keep goes into `saved_answers` in `config/user.json` as {q, a, note}. The user pastes and submits. If the box has a length limit or the text was cut, count the characters and give a version that fits. Fact boxes that ask to pick skills or domains: name the ones the context proves, and which to take out.
- **yc** [job] / **linkedin** [check <pasted text>]: text to paste, saved in `profiles/profiles.json` as `yc` and `linkedin` items {field, limit, text, note}. LinkedIn limits: headline 220, About 2,600, experience 2,000. Never open LinkedIn with a browser tool. `linkedin notes`: write the missing connection notes (200 characters or fewer) and, where a better text than the page's own is worth it, `followup` for after the person accepts; they show in the page's LinkedIn section. `linkedin per day <number>`: sets `linkedin_per_day` in `config/user.json` (10 if not set, 20 at most). **Asked to send requests or messages there: no.** LinkedIn bans tools that act for a member and the account can be restricted or closed. Point to the LinkedIn section: one button copies the note and opens the profile, the user presses Connect and Send.
- **projects** [plan | build <idea> | improve | for <job>]: which built project proves which kind of role. **Choose by the jobs:** count the Missing and Partial rows over all saved open jobs; the most common gap that a small real project can close is the next build. `improve`: test the weakest built project harder, on a new set that is frozen before the code changes, fix what fails, score once on a second new set, and report that number even when it is lower. **After every build or improvement, in the same turn:** two bullets and the change log in the context of every hub, `skills_held`, the resumes that use it, every letter or gap that says the user has not done it (jobs already applied to stay as they were sent), the portfolio with its animation and code link, the repo (push after a yes), the brief, the code archive. `build`: write real code with tests, run it, keep only measured numbers, write a README, then add it as built with exactly two points. Needs a GPU, paid key or private data = give the user a notebook to run; it stays planned until they send results. Never on a resume before that. `scripts/project_brief.js` makes a Word brief.
  - **`for <job>`: projects made for one posting.** Use it when the user wants better projects for a job they care about.
    1. **Read the whole posting.** If the employer's page comes back cut or empty, read the same posting on another board and compare the title, place and date. Write in one sentence what the team really does all day.
    2. **Pick by that sentence and by the gaps.** One project does a small version of the team's own work. The second closes the largest named tool or skill gap. Each has to be something the user can explain and run.
    3. **Check first what runs here** (simulators, databases, packages). Use the real tool where it runs; say plainly what is simulated.
    4. **Measure honestly.** Plant problems whose answer is known, include healthy cases to count false alarms, keep the final cases apart from the ones used while building, and report the misses. Look at the finished page yourself in a browser: a wrong result often shows there first. If a stricter way to score exists, use it.
    5. **Deadline near or passed:** finish the resume and letter, check the PDFs and send them to the user at once with "apply now". The portfolio, brief, context and archive come after that.
    6. **Then look at every other saved job.** Search all open letters, gaps and review rows for the new skill and its other names (for tracing: OpenTelemetry, observability, monitoring). Swap the project in where it proves more than the one it replaces, correct every sentence that is no longer true, and score again. A job that crosses `min_match` is shown and gets contacts. Jobs already applied to stay as they were sent.
    7. Tell the user what to read before an interview: the brief, the files that matter, and any skill now on the resume that they must be able to talk about.

## Facts and tracking

- **context** [show | add <fact> | questions]: a fact about the person goes into every hub, a search preference only into that hub. Titles and dates change only when the user states the new value. After a new job, skill or project: add the skill to `skills_held`, then rework the kits and hidden roles that ask for it. Save a copy to Drive. **Used with another assistant:** the file starts with "Start here: for any AI assistant" (template in `profile_template.md`); keep it true: Drive links for that country, the visa line, what to skip. When the user says another assistant changed something, read the sent-emails sheet and the Drive copy first and bring the hub up to date. **Before every change** compare the Drive copy with the hub copy; when they differ, merge the other assistant's lines in, never replace them. Then upload the new file and rename the one before it to "OLD - <name> (<date>)", so the plain name is always the newest. Every change ends with a line in the change log: date, who, what. Check old tables too: a built project must not still stand under "planned".
- **status** [job] [new status]: read the page's tracking first (`db_list`, collection `track`). With nothing: closing within 7 days, ready to apply, applied 7+ days ago with no reply, people not contacted, open questions, last run.
- **inbox** [all | applied only]: the runbook's "Inbox run", now: interviews, online assessments, take-homes, offers and recruiter questions from companies the user applied to through the hub. They show bright at the top of the page until a completion email comes ("thank you for completing the test") or the user presses **I finished it**; then they move to the Completed list, where **Not finished yet** brings them back. "We received your application" for a saved job marks it as Applied, and a clear "no" marks it as Rejected; an unclear mail is only named. **Every mail that needs an answer comes with a finished reply**, on the page and in the chat, ready to copy; the user sends it (runbook, "Reply text"). `inbox reply <company>`: read that company's mails again and write the reply now, also when the user pastes or shows the mail. `inbox rejections <since>`: look back for missed ones. `inbox label`: only when asked, makes a Gmail label "Applications" and moves the application mails there (show the count and the range first; leave mails that still need the user in the inbox; never private mail). The connection moves one mail per call and cannot make filters: for old and future mail give the user the search text and the Gmail filter steps. `all` also reports other companies (saved as `inbox_scope`). To be told without asking: `setup.py tasks <folder> --inbox`.
- **link** [update]: the public general resume (no phone), open to anyone with the link, only after the user said yes to sharing it once. The runbook's "General resume" section keeps it current: a new file, shared by link, and the new link saved everywhere it is used, the portfolio included. Never share anything else.

## Emails

- **emails** [company | ready]: verified work emails through Apollo, for people at companies with a shown role. At most 4 per company and 25 lookups without asking. Accept only a current employee and an email Apollo marks verified. Write a short personal email each (under 120 words, one true hook, one small ask). The user sends it. New jobs get this without a command only while the user has the contact task on (runbook, "Contact run"): named people, job card, address sheet, then the sent-emails sheet as "Draft coming". A posting that asks not to contact the team = form only. Never sequences, campaigns, lists or guessed addresses. Report the credits.
- **sheet** [add | refresh | new]: one Google Sheet per hub ("Emails", or "Emails - <Country>"). Tabs Sheet1, Sheet2, ...; columns Name, Company, Email; 100 people per tab; no repeats. `refresh` reads it into `data/email_list.json`.
- **outreach** [status | <count> | show | approve <all or emails> | schedule <time> <days> from <date> | sent <email> | stop <email>]: personal emails to people at companies with an open role (tailored resume) and without one (general resume). Follow the runbook's "Outreach run". With nothing: `tools/outreach.py analyse`, then `status`.
  - Drafts are free to make; **by default sending waits for the user's yes to those exact emails**. When the user says in chat not to ask, set `outreach.approval` to "auto": emails then leave by the schedule, a day or more after they were written, and the user can write STOP in the sent-emails sheet. Tell them so. When the user wants to press send himself, set it to "self": the runs write a draft for everyone at a company with an open role, each with a planned send date, and never send. Show each one in full (to, subject, text, attached file), then ask. They may also open Gmail and press send there: `outreach sent <email>` records it.
  - `show`: every waiting email in full. `approve`: only after the user has been shown those emails; `tools/outreach.py mark <hub> <email> approved` for each, then publish.
  - `schedule`: save `send_time` or `send_slots` (several times, the day's number shared over them), `send_days`, `send_from`, `send_tz`, `start_per_day` and `max_per_day` under `outreach` in each hub's `config/user.json`, publish, then `setup.py tasks <folder> --outreach` prints one task per country at its own local time. Each task sends the approved emails, then writes the drafts for the next send day. A yes to the schedule alone is not a yes to emails nobody has seen; only the user's own words about approval switch that off.
  - Sent-emails sheet: one Google Sheet with a tab per country, holding every email with its subject, text, resume, job description and status. Make it once (`tools/outreach.py rows`), save its id as `sent_sheet`.
  - Refuse one text to many people, tracking pixels, bought lists and false "Re:" subjects. Say why: Gmail blocks it, it breaks its rules, and it gets almost no replies.

## Portfolio

- **portfolio** [review | redesign | update]: work on a branch, never on the live one.
  - `review`: compare every title, date and number with the context; list what is wrong before any design work.
  - `redesign`: **open the user's own site first and keep its look**: colors, type, shapes, wording they chose. Improve it; do not replace it with a new style unless they ask. Calm, with a lot of empty space and little text. Use their photo, with location data taken out of the file. Within ten seconds a visitor sees name, what they do, best work, resume, contact. Every number comes from the context. Must work on a phone, with a keyboard, and for people who asked for less motion. No splash screen.
  - **Experience and Projects are never mixed.** Two menu items with exactly those names, two pages, two clearly different layouts: Experience is a dated list of jobs, newest first, always open; Projects is a gallery in its own color. Sorting test: "was the user employed to build this?" Yes = it stays inside that job, with "Built at <company>" on its page. No = Projects. Each item appears once. No "Selected work", no mixed grid, no tabs.
  - **Transitions:** the browser's own page transitions (a picture grows into its page and back; one wipe between the two areas) and one scroll moment that leads from Experience to Projects. Plain links, one or two moving parts at a time, a normal page load where the browser has none. Keep small moving details the user made, such as a logo that turns with the scroll: read their code before replacing anything.
  - A visible "Pause animations" button, because the drawings loop.
  - **Every project has its own animation** that shows what it does, and so does every project added later: write the scene in the same turn as the project. It loops without a jump, runs only on screen, stands still for people who asked for less motion, and says on the page that it is a drawing unless it plays real recorded data. The build must fail when a project has none.
  - Largest content within 2.5 seconds.
  - Show it (pictures or a preview) and get a yes before it replaces the live site.
  - **After it is live:** open the real address (home, Experience, Projects, the resume address), check the resume opens without a sign-in, and check the push the same way as a repo.
