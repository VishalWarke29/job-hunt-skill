# Move to another account, or restore a backup

A account cannot see another account's private pages, database, scheduled tasks or connections. So the hub is copied: the old account makes a backup, the new account builds the same hub from it.

**What is the same after the move:** the page, every role, resume, letter, posting, person, email text, context, setting, saved answer and tracked status, and the scheduled tasks with their times and prompts. **What changes:** the page links and their ids. **What does not move by itself:** connections, chats, the assistant's own settings and memory, and the skill.

Google Drive, the Google Sheets, Gmail drafts, GitHub repos and the portfolio are not in the app. They stay where they are, and the saved ids keep working when the user connects the **same** Google and GitHub accounts.

## In the old account

1. **Stop the scheduled tasks first**, after the user's yes, so nothing changes during the copy and two accounts never write to the same sheets. Pause them, do not delete them.
2. `config/tasks.json` in each hub must match the live tasks (`list_triggers`): name, time, model, on or off, prompt. Update and publish it if not.
3. The context must be complete: any fact, rule or answer given in a chat and not saved is lost in the move. Save it now. Then compare the hub's context with the newest one in Drive and merge.
4. The user opens each hub page on a computer, presses **Make full backup** near the bottom and saves every part. One hub can have 2 or more parts of up to 25 MB.
5. Work that is only in this workspace (repos not pushed, drafts) is not in a hub: list it, and save it to Drive as a zip or a git bundle.
6. Tell them the list for the new account: the backup files, this skill's file, and the connections (below). The old hubs stay as they are until the new ones are checked. Never delete them unasked.

## In the new account

Say at the start what will happen and that it takes one session. Ask for the backup files of **every** hub before you begin: they are attached in the chat (over 30 MB in all: in two messages) or in Drive.

1. `python3 scripts/setup.py doctor`. Look with `list_artifacts` for hubs with the same titles that are `mine`: if one exists, stop and ask whether to update it. Never make a second set.
2. `python3 scripts/move.py unpack move <all zip files>`. It checks every file. It empties the old ids, so nothing can write to the old hubs.
3. **Connections**, one line each: Google Drive, Google Sheets, Gmail (each address named in `contact_by_country` and `drive_copies`), Apollo, GitHub with the app. Read one saved id of each to prove it is the same account. A connection that is missing does not stop the move; name it at the end.
4. **Publish each hub.** `python3 scripts/move.py list move "<hub>"` prints the title, icon, capabilities and the files in groups. First call: `publish_files` with no slug, the title, icon and capabilities as printed, and the first group (page, settings, data). Then one call per group of PDFs with the new slug and the fresh `base_version`. `as` = the path in the list, `path` = folder + "/" + that path. It is private.
5. Save the new ids, once per hub: `python3 scripts/setup.py link move "<hub>" slug=<slug> url=<url>`. When all hubs have theirs: `python3 scripts/move.py relink move`, and publish the files it names in each hub.
6. **Tracking:** `move/_tracking/<hub>/` has one file per role. Write them with `db_write_files`: `op` "set", `path` "track/<file name without .json>", at most 50 a call, one call at a time. Then `db_list` must give the same number as `_index.json`.
7. **Verify:** save the `list_files` answer of each hub to a file and run `python3 scripts/move.py verify move "<hub>" <file>`. It must say that all files are the same. Repair and run it again if not. Then run the kit check on the live list. Open the page, or ask the user to: roles, one download, one tracked status.
8. **Drive test:** upload one small file to the saved context folder and trash it again. If Drive refuses the old folders, because they were made through another connection, say so, make new folders and save their ids with `setup.py link`.
9. **Schedule, last:** only when the user says the tasks in the old account are off, and only the tasks they say yes to by name (the saved list is not a yes). `python3 scripts/move.py tasks move` prints them. Create those marked ON, one call at a time, exactly as printed; choose the saved model in each task's settings if the tool cannot set it. Tasks marked OFF are not created. Check the first run (setup.md, section 7).
10. Add a change-log line to the context of every hub and to the Drive copies: moved, date, new links. Do the same with any file that names the old links.
11. Tell the user in short points: the new links, files checked per hub, tracked roles, tasks on, and what is missing.

## Rules

- A backup holds personal data and other people's work emails. It is never made public or put in a repo, and never sent to anyone else.
- Passwords, keys and codes are never in a backup and never asked for in chat. The user signs in to each connection.
- A file that fails its check is never used. Ask for that part again.
- Only one account runs the schedule at a time.
