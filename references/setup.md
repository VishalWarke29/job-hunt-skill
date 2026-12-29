# Setup for a new person, account or device

Do this when no hub is found (see "Start of every command" in SKILL.md). Everything is made by `scripts/setup.py`, so do not build hub files by hand. Tell the user in one line what you are about to do, and keep questions few.

## 1. Look at the tools

- `python3 scripts/setup.py doctor`. Fix what it can fix; say plainly what is missing.
- With ToolSearch, see what is connected. Say in one line each what is on and what it is for:

| Tool | Needed? | For |
|---|---|---|
| Artifacts (`mcp__claude-artifacts__*`) | yes, for the hub page | the page with roles, downloads and tracking |
| Web search | yes | finding and checking jobs |
| Google Drive | recommended | copies of every resume and letter |
| Google Sheets | optional | the email list |
| Apollo.io | optional, uses the user's credits | verified work emails |
| Gmail | optional | drafts and bounce checks |
| GitHub, with the GitHub app | optional | the portfolio |
| Scheduled tasks (`create_trigger`) | recommended | the hourly search and kit builder, each only after a yes |

A missing connector never stops setup. The user connects it in the app under Customize (or Settings), Connectors, then runs `/job-hunt connect`. Suggest it once.

## 2. Ask, in one go

1. Their resume (PDF, Word or .tex) and links.
2. **Which country or countries?** None or "anywhere" is a fine answer.
3. Roles they want, level, places, remote or not.
4. Right to work in each country. If they skip it: NOT SET, never guessed.
5. How often to search: every hour, every 3 hours or once a day. Say that every run uses their plan's usage, so hourly in several countries uses the most.

Read the resume yourself and list back the jobs, titles and dates you will lock. They confirm those before anything is built. Ask about anything unclear; never fill a hole. For each job also ask in a few words what the company does (`about` in the answers file); the resume shows it next to the name.

## 3. Build

1. `python3 scripts/setup.py example answers.json`, replace every value with the user's, then `python3 scripts/setup.py init answers.json job-hunt-setup`.
2. Countries decide the names, always the same way:

| The user says | What is made |
|---|---|
| no country | one hub, "<Name> job hunt hub" |
| one country | one hub, "<Name> job hunt hub - <Country>" |
| several countries | one hub per country, each named with its country |
| later adds a country to a general hub | the general hub is renamed to its own country first, then the new one is made |

3. Build the general resume once: in the hub folder, `python3 tools/jobhunt.py resume resume/main.tex specs/Master.json resumes`. Improve the summary in `specs/Master.json`, keep it to 1 page, show it to the user.

## 4. Publish each hub

For each folder in `job-hunt-setup/`: `publish_files` with no slug, `title` = the hub's title, `icon` "briefcase", `capabilities` `{"db": {}, "downloads": {}}`, and every file in the folder (`as` = its path inside the folder). It is private to the user. Then:

`python3 scripts/setup.py link job-hunt-setup "<hub>" slug=<slug> url=<url>`

When all hubs are published, publish `config/user.json` once more to each, so every hub knows its own slug and the others.

## 5. Drive and sheet (if connected)

Make the folders that `init` printed (create_file with the folder type). Look first: reuse a folder with the same name in that parent. Make the `Emails` sheet with one tab `Sheet1` and the header Name, Company, Email. Save the ids:

`python3 scripts/setup.py link job-hunt-setup "<hub>" drive=<id> resumes=<id> covers=<id> jds=<id> context=<id> briefs=<id> sheet=<id>`

**A country with its own Google account** (another email address in its contact details): the user adds that account to Gmail and to Google Drive separately, in the app's plugin or connector page, "Add another account". Then make "Resumes - <Country>" and "Cover letters - <Country>" in that account's Drive and save them:

`python3 scripts/setup.py link job-hunt-setup "<hub>" copy_account=<email> copy_resumes=<id> copy_covers=<id>`

Copy the resumes that exist already once, then set `from` in that hub's `data/outreach.json` to the address, after one test email to the user.

Publish `config/user.json`, `data/email_list.json` and `profiles/profiles.json` again. A public resume link is made only if the user asks (`/job-hunt link`).

## 6. First search, by hand

Run `search` once now, with the user there. It proves the whole path before anything runs alone: live links, a real kit, the page, the downloads. Ask the user to open the hub and press Download resume on one role.

## 7. Schedule

1. List the existing scheduled tasks. Reuse one with the same name; never make a second.
2. `python3 scripts/setup.py tasks job-hunt-setup --every <hours>` (add `--contacts` only if Apollo is connected and the user wants it, because it spends credits; add `--inbox` if Gmail is connected and the user wants to be told about interviews and assessments; add `--outreach` only if Gmail is connected and the user asked for daily email drafts). It prints name, times and prompt for each task. Times are in UTC and no two tasks share a minute.
3. Show the user the names, times, what each one does and what it can cost. **Ask for a yes to each task by name; create only those.** No answer = no task: the command does the same work by hand. Create them **one call at a time** with `create_trigger`: `name`, `cron_expression`, `prompt` and, where printed, `notifications` exactly as printed, `initiation` "human_request". The inbox check has push on: it reaches a phone only if the user has the app there with notifications on.
4. Read each answer: if a task will stop and ask for approval, tell the user to turn on automatic approval in that task's settings, because nobody is there to answer at night.
5. Publish `config/user.json` and `config/tasks.json` (names, times, model and full prompts, so the schedule can be made again in another account). Save the model of the tasks there as `schedule_model`: a mid-size one, not the largest, which can hit its own limit and stop the runs without a message. The user can change it at any time (`schedule`, "Model").
6. **Check the first run.** After the first scheduled time, look at `runs[]` in each hub: "started" and then a finished entry. No "started" = the task is not running or cannot save; "started" only = it stopped half way. Say which. Never report the schedule as working before a run has saved something. If you cannot wait, offer one check-in at that time.

If the session has no scheduling tool, say so: the user runs `/job-hunt search` by hand.

## 8. Finish

`python3 scripts/setup.py check job-hunt-setup` must print 0 problems. Tell the user in short points: the hub link, what is connected, what is scheduled and when, what waits on them.

## Add a country later

1. Rebuild the local folder from the live hubs first (`list_files`, `read_file`): one subfolder per hub, plus `answers.json`. If it is gone, make it again from the context file.
2. `python3 scripts/setup.py add-country job-hunt-setup "<New>"`. If the only hub is the general one, ask which country its saved jobs belong to and add `--current "<Country>"`.
3. Do every line it prints, in order. RENAME keeps the same artifact, folder, sheet or task and changes only its name; nothing is deleted. Roles in the renamed hub that belong to another country move to that country's hub.
4. Run section 7 again: `tasks` spreads the minutes again, so update the existing tasks with the new name, times and prompt.

## Same person, new device or new chat

Nothing to set up. The hub is in their account, so the skill finds it. A **different account** cannot see the old account's hub: follow `references/move.md`, which makes the same hubs there from a backup.

## Without artifacts (another assistant)

Run sections 1 to 3. Keep `job-hunt-setup/` as the data folder and read and write there instead of publishing. No page, no tracking buttons, no scheduling: `search` runs when asked, and statuses live in `data/jobs.json`. Without `pdflatex`, give the .tex file and say it compiles on overleaf.com.
