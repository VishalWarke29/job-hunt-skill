#!/usr/bin/env python3
"""Setup for the job-hunt skill. Works for any person, any account, any country. Python standard library only.

  setup.py doctor                                 check this machine: PDF tools, Excel, a real one-page test build
  setup.py example <answers.json>                 write an example answers file to fill in
  setup.py init <answers.json> <folder>           make one ready-to-publish hub folder per country (or one general hub)
  setup.py link <folder> <hub> key=value ...      save ids after they exist: slug, url, resumes, covers, jds, sheet, drive, context, briefs, public_link, copy_account, copy_resumes, copy_covers
  setup.py add-country <folder> <new country> [--current <country>]
                                                  add a hub; a general hub is first renamed to --current. Prints every rename to do
  setup.py tasks <folder> [--every <hours>] [--contacts] [--inbox] [--closed] [--outreach]   print the scheduled tasks to create: name, times, full prompt
  setup.py check <folder>                         is everything filled in and consistent?

<folder> keeps one subfolder per hub ("General", "India", "US" ...). Publish each subfolder as one hub.
Rules: no country given = one hub called General, with no country in any name. Any country given = every name carries its country.
"""
import json, os, re, shutil, subprocess, sys, tempfile, unicodedata, datetime
HERE = os.path.dirname(os.path.abspath(__file__)); SKILL = os.path.dirname(HERE)
A = lambda *p: os.path.join(SKILL, 'assets', *p)
rd = lambda p: json.load(open(p, encoding='utf-8'))
def wr(p, x):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f: f.write(x if isinstance(x, str) else json.dumps(x, indent=1, ensure_ascii=False))
G = 'General'
sfx = lambda c: '' if c == G else ' - ' + c
ALIAS = {'usa': 'US', 'us': 'US', 'united states': 'US', 'united states of america': 'US', 'america': 'US', 'uk': 'UK', 'united kingdom': 'UK', 'great britain': 'UK', 'england': 'UK',
         'uae': 'UAE', 'europe & uk': 'Europe and UK', 'uk and europe': 'Europe and UK', 'eu': 'Europe', 'general': G, 'anywhere': G, 'any': G, 'remote': G}
def country(c):
    c = re.sub(r'\s+', ' ', str(c)).strip(); k = ALIAS.get(c.lower())
    return k or (c if c != c.lower() else c.title())
def countries(L):
    out = list(dict.fromkeys(country(c) for c in (L or []) if str(c).strip()))
    return [c for c in out if c != G] or [G]
def folder(c): return re.sub(r'[^A-Za-z0-9 _-]', '', c)
def tex(t):
    t = str(t)
    for a, b in [('\\', '\0'), ('&', r'\&'), ('%', r'\%'), ('#', r'\#'), ('_', r'\_'), ('$', r'\$'), ('{', r'\{'), ('}', r'\}'), ('~', r'\textasciitilde{}'), ('^', r'\textasciicircum{}'), ('\0', r'\textbackslash{}')]: t = t.replace(a, b)
    return t.replace('–', '--').replace('—', '---')
def prefix(name):
    s = unicodedata.normalize('NFKD', name.replace('ł', 'l').replace('Ł', 'L').replace('ø', 'o').replace('Ø', 'O').replace('ß', 'ss')).encode('ascii', 'ignore').decode()
    return re.sub(r'[^A-Za-z0-9]+', '_', s).strip('_')
EXAMPLE = {
 "name": "Alex Example", "countries": [], "default_country": "",
 "contact": {"default": {"email": "alex@example.com", "phone": "+1 555 010 0100"}},
 "links": [["LinkedIn", "https://linkedin.com/in/alex-example"], ["GitHub", "https://github.com/alex-example"]],
 "roles": ["Data Analyst", "Product Analyst"], "tracks": [], "level": "entry level to 3 years", "years_experience": 2,
 "location_preferences": "anywhere, remote or hybrid", "work_authorization": {}, "min_match": 75, "search_every_hours": 1,
 "education": [{"school": "Example University", "degree": "Bachelor of Science, Statistics", "dates": "Aug 2019 - May 2023", "coursework": "Statistics, Databases, Machine Learning"}],
 "experience": [{"title": "Data Analyst", "company": "Example Foods", "location": "Austin, TX", "dates": "Jun 2023 -- Present", "current": True, "about": "Grocery chain with 12 stores in Texas", "tech": "SQL, Python, Tableau",
                 "facts": ["Built weekly sales dashboards in Tableau used by 12 store managers.", "Wrote SQL checks that caught duplicate orders before month-end reports.", "Automated a manual Excel report in Python, saving about 6 hours a week."]}],
 "projects": [{"name": "Bike Share Demand Study", "status": "built", "stack": "Python, pandas, scikit-learn", "bullets": ["Built a demand forecast on two years of public bike trips.", "Compared three models on a held-out month and reported the error of each."]}],
 "skills_heading": "Technical Skills", "tech_label": "Tech",
 "skills": [["Languages", "Python, SQL"], ["Tools", "Tableau, Excel, pandas, scikit-learn"]], "skills_held": ["Python", "SQL", "Tableau", "Excel", "pandas", "scikit-learn"]}
def validate(a):
    e = []
    for k in ('name', 'contact', 'roles', 'experience', 'education', 'skills'):
        if not a.get(k): e.append('missing: ' + k)
    d = (a.get('contact') or {}).get('default') or {}
    for c in countries(a.get('countries')):
        x = {**d, **((a.get('contact') or {}).get(c) or {})}
        if not re.match(r'^[^@\s]+@[^@\s]+\.[^@\s]+$', x.get('email', '')): e.append('no valid email for ' + c)
    for x in a.get('experience') or []:
        for k in ('title', 'company', 'dates', 'facts'):
            if not x.get(k): e.append('experience "%s" has no %s' % (x.get('company', '?'), k))
    for x in a.get('projects') or []:
        if x.get('status') not in ('built', 'planned'): e.append('project "%s": status must be built or planned' % x.get('name'))
        if x.get('status') == 'built' and len(x.get('bullets') or []) != 2: e.append('project "%s": give exactly two bullets' % x.get('name'))
    if a.get('name') and not prefix(a['name']): e.append('the name has no Latin letters: ask for the spelling they use on applications')
    return e
def shown(x):
    """A profile link reads as its short address (linkedin.com/in/name); any other link by its name."""
    u = re.sub(r'^https?://(www\.)?', '', x[1]).rstrip('/')
    return u if re.match(r'(linkedin\.com/in|github\.com)/', u, re.I) and len(u) <= 38 else x[0]
def layout(a, u, c):
    t = open(A('main.tex'), encoding='utf-8').read(); ct = u['contact_by_country'][c]
    sp = lambda x: tex(x).replace(' ', r'\cvsp ')   # real space characters in the header (see main.tex)
    li = [sp(ct['phone'])] if ct.get('phone') else []
    li += [r'\href{mailto:%s}{%s}' % (ct['email'], tex(ct['email']))] + [r'\cvlink{%s}{%s}' % (x[1].replace('%', r'\%').replace('#', r'\#'), sp(shown(x))) for x in a.get('links', [])]
    ed = '\n'.join(r'\cvschool{%s}{%s}{%s}' % (tex(x['school']), tex(x.get('degree', '')), tex(x.get('dates', ''))) for x in a['education'])
    for k, v in (('%%PAPER%%', u['paper']), ('%%NAME%%', sp(a['name'])), ('%%CONTACT%%', '\\cvsp|\\cvsp%\n'.join(li)), ('%%EDUCATION%%', ed.rstrip())): t = t.replace(k, v)
    return t
def master(a):
    cur = a['experience'][0]
    return {"company": "Master", "file_stem": prefix(a['name']) + '_Resume', "public": True, "summary": tex(a.get('summary') or ('%s with experience at %s. Works with %s.' % (cur['title'], cur['company'], ', '.join((a.get('skills_held') or [])[:4]) or a['skills'][0][1]))),
            "experience": [dict(title=tex(x['title']), location=tex(x.get('location', '')), company=tex(x['company']), dates=tex(x['dates']), bullets=[tex(f) for f in x['facts'][:5]], tech=tex(x.get('tech', ''))) for x in a['experience'][:4]],
            "projects": [dict(name=tex(x['name']), stack=tex(x.get('stack', '')), bullets=[tex(b) for b in x['bullets']]) for x in a.get('projects', []) if x['status'] == 'built'][:2],
            "skills": [[tex(k), tex(v)] for k, v in a['skills']], "jd_keywords": a['roles'][:1], "cover_letter": ""}
def profile(a, u, c):
    t = open(os.path.join(SKILL, 'references', 'profile_template.md'), encoding='utf-8').read(); ct = u['contact_by_country'][c]
    wa = (a.get('work_authorization') or {}).get(c) or (a.get('work_authorization') or {}).get('default') or 'NOT SET (never guess it; ask)'
    exp = '\n'.join('| %s | %s | %s | %s |' % (x['company'], x['title'], x.get('location') or 'NOT SET', x['dates']) for x in a['experience'])
    bank = '\n\n'.join('### %s: %s\n\n%s%s' % (x['company'], x['title'], '\n'.join('- ' + f for f in x['facts']), '\n- Tools: ' + x['tech'] if x.get('tech') else '') for x in a['experience'])
    pj = lambda s: [x for x in a.get('projects', []) if x['status'] == s]
    built = '\n'.join('| %s | built | %s | %s |' % (x['name'], x.get('stack', ''), ' / '.join(x['bullets'])) for x in pj('built')) or '| none yet | | | |'
    plan = '\n'.join('- %s (planned): %s' % (x['name'], x.get('stack', '')) for x in pj('planned')) or '- none'
    last = a['experience'][0]
    F = {'NAME': a['name'], 'DATE': str(datetime.date.today()), 'COUNTRY': 'any country (general search)' if c == G else c, 'PHONE': ct.get('phone') or 'none', 'EMAIL': ct['email'], 'LINKS': ' · '.join(x[0] + ': ' + x[1] for x in a.get('links', [])) or 'none',
         'ROLES': ', '.join(a['roles']), 'TRACKS': ', '.join(a.get('tracks') or []) or 'one track only', 'LEVEL': a.get('level') or 'NOT SET', 'LOCATION': (a.get('location_by_country') or {}).get(c) or a.get('location_preferences') or 'NOT SET', 'AUTH': wa,
         'BOARDS': ', '.join(u['boards_by_country'][c]), 'MIN': str(u['min_match']), 'LOCKED': exp, 'EDU': '\n'.join('- %s, %s, %s' % (x['school'], x.get('degree', ''), x.get('dates', '')) for x in a['education']), 'BANK': bank, 'BUILT': built, 'PLANNED': plan,
         'SKILLS': '\n'.join('- %s: %s' % (k, v) for k, v in a['skills']), 'PREFIX': u['file_prefix'],
         'INTRO': ('%s at %s' if last.get('current') else 'most recently %s at %s') % (last['title'], last['company']), 'SALARY': a.get('salary') or 'NOT SET', 'START': a.get('start_date') or 'NOT SET', 'RELOCATE': a.get('relocate') or 'NOT SET'}
    return re.sub(r'\{\{(\w+)\}\}', lambda m: F[m.group(1)], t)
def make_user(a, C):
    B = rd(os.path.join(SKILL, 'references', 'boards.json')); ct = a['contact']; d = ct.get('default', {}); u = {'name': a['name'], 'file_prefix': a.get('file_prefix') or prefix(a['name']), 'links': a.get('links', [])}
    dc = country(a['default_country']) if a.get('default_country') else C[0]
    u.update(default_country=dc if dc in C else C[0], min_match=a.get('min_match', 75), search_every_hours=a.get('search_every_hours', 1), years_experience=a.get('years_experience'), skills_held=a.get('skills_held', []),
             contact_by_country={c: {**d, **ct.get(c, {})} for c in C}, hubs={c: {'slug': '', 'title': a['name'] + ' job hunt hub' + sfx(c), 'url': ''} for c in C},
             drive_folder_id='', drive_folder_url='', drive_context_folder='', drive_project_briefs_folder='', drive_resume_folders={}, drive_cover_folders={}, drive_jd_folders={}, drive_copies={}, public_resume_links={}, email_sheets={},
             boards_by_country={c: a.get('boards', {}).get(c) or B['boards_by_country'].get(c) or B['boards_by_country']['Other'] for c in C}, company_boards={c: B['company_boards'].get(c) or B['company_boards'].get('US' if c == G else c, []) for c in C}, company_boards_per_run=6,
             saved_answers=a.get('saved_answers', []), skills_heading=a.get('skills_heading') or 'Skills', tech_label=a.get('tech_label') or 'Tools',
             company_about={x['company']: tex(x['about']) for x in a['experience'] if x.get('about')})
    return u
def per_hub(u, c, a=None):
    x = json.loads(json.dumps(u)); x['country'] = c; x.update({k: v for k, v in u['contact_by_country'][c].items() if k in ('email', 'phone')})
    x['paper'] = 'letterpaper' if c in ('US', 'Canada') or (c == G and str(x.get('phone', '')).replace(' ', '').startswith('+1')) else 'a4paper'
    if a is not None:
        w = []
        if not ((a.get('work_authorization') or {}).get(c) or (a.get('work_authorization') or {}).get('default')): w.append('Tell the assistant your work authorization' + ('' if c == G else ' for ' + c) + ', so form answers are right.')
        if not a.get('salary'): w.append('Tell the assistant your salary expectation and earliest start date, if you want them saved.')
        x['waiting_on_you'] = w
    return x
def hub_files(a, u, c, root):
    d = os.path.join(root, folder(c)); x = per_hub(u, c, a)
    wr(d + '/config/user.json', x); wr(d + '/config/match_rules.json', a.get('match_rules', [])); wr(d + '/context/profile.md', profile(a, x, c)); wr(d + '/resume/main.tex', layout(a, x, c)); wr(d + '/specs/Master.json', master(a))
    wr(d + '/data/jobs.json', {'updated': '', 'runs': [], 'jobs': []}); wr(d + '/data/specs.json', {}); wr(d + '/data/jds.json', {})
    wr(d + '/data/email_list.json', {'updated': '', 'sheet_title': 'Emails' + sfx(c), 'sheet_url': '', 'sheet_id': '', 'stats': {}, 'contacts': []})
    wr(d + '/data/alerts.json', {'checked': '', 'accounts': [], 'items': []})
    wr(d + '/data/outreach.json', {'updated': '', 'from': x['email'], 'template_ready': False, 'sent': {}, 'bounced': [], 'skip': [], 'log': [], 'sheet_rules': {'columns': ['Name', 'Company', 'Email'], 'max_rows_per_tab': 100, 'next_tab': 'Sheet2'}})
    wr(d + '/data/outreach_queue.json', {'updated': '', 'emails': []})
    wr(d + '/profiles/profiles.json', {'updated': '', 'resume_link': '', 'drive_folder': '', 'linkedin': [], 'yc': []})
    page(d, x['hubs'][c]['title']); tools(d)
def page(d, title): wr(d + '/index.html', open(A('hub', 'index.html'), encoding='utf-8').read().replace('<title>Job hunt hub</title>', '<title>%s</title>' % title.replace('&', '&amp;').replace('<', '&lt;'), 1))
def tools(d):
    os.makedirs(d + '/tools', exist_ok=True)
    for f in ('jobhunt.py', 'kit_check.py', 'kit_packs.py', 'ats_review.py', 'resume_match.py', 'posting_lines.py', 'vocab.py', 'outreach.py', 'company_feeds.py', 'project_brief.js'): shutil.copy(os.path.join(HERE, f), d + '/tools/' + f)
    shutil.copy(os.path.join(SKILL, 'references', 'runbook.md'), d + '/tools/runbook.md')
def hubs(root):
    H = {}
    for f in sorted(os.listdir(root)):
        p = os.path.join(root, f, 'config', 'user.json')
        if os.path.exists(p): u = rd(p); H[u['country']] = (os.path.join(root, f), u)
    if not H: sys.exit('STOP: no hub folder with config/user.json in ' + root)
    return H
SHARED = ['default_country', 'hubs', 'contact_by_country', 'boards_by_country', 'company_boards', 'drive_folder_id', 'drive_folder_url', 'drive_context_folder', 'drive_project_briefs_folder', 'drive_resume_folders', 'drive_cover_folders', 'drive_jd_folders', 'drive_copies', 'public_resume_links', 'email_sheets', 'search_every_hours', 'scheduled_tasks']
def sync(H, u):
    for c, (d, x) in H.items():
        for k in SHARED:
            if k in u: x[k] = u[k]
        wr(d + '/config/user.json', x)
def init(ap, root):
    a = rd(ap); e = validate(a)
    if e: sys.exit('STOP: fix the answers first:\n  - ' + '\n  - '.join(e))
    if os.path.isdir(root) and any(os.path.exists(os.path.join(root, f, 'config')) for f in os.listdir(root)): sys.exit('STOP: %s already holds a setup. Use add-country, or another folder.' % root)
    C = countries(a.get('countries')); u = make_user(a, C); wr(root + '/answers.json', a)
    for c in C: hub_files(a, u, c, root)
    print('Made %d hub%s:' % (len(C), '' if len(C) == 1 else 's'))
    for c in C: print('  %s  <-  %s' % (u['hubs'][c]['title'], os.path.join(root, folder(c))))
    drive_plan(a['name'], C)
def drive_plan(name, C):
    print('Drive: make one folder "%s Job Hunt", then inside it: "Context and tracker", "Project briefs"%s' % (name, ''.join(', "%s%s"' % (n, sfx(c)) for c in C for n in ('Resumes', 'Cover letters', 'Job descriptions'))))
    print('Email sheet title%s: %s' % ('' if len(C) == 1 else 's', ', '.join('"Emails%s"' % sfx(c) for c in C)))
KEYS = {'resumes': 'drive_resume_folders', 'covers': 'drive_cover_folders', 'jds': 'drive_jd_folders', 'sheet': 'email_sheets', 'public_link': 'public_resume_links'}
def link(root, c, kv):
    H = hubs(root); c = c if c in H else country(c)
    if c not in H: sys.exit('STOP: no hub "%s". Hubs: %s' % (c, ', '.join(H)))
    d, u = H[c]
    for x in kv:
        k, _, v = x.partition('='); v = v.strip()
        if not v: sys.exit('STOP: %s has no value' % k)
        if k in ('slug', 'url'): u['hubs'][c][k] = v
        elif k in KEYS: u.setdefault(KEYS[k], {})[c] = v
        elif k in ('copy_account', 'copy_resumes', 'copy_covers'): u.setdefault('drive_copies', {}).setdefault(c, {})[k[5:]] = v
        elif k == 'drive': u['drive_folder_id'] = v; u['drive_folder_url'] = 'https://drive.google.com/drive/folders/' + v
        elif k == 'context': u['drive_context_folder'] = v
        elif k == 'briefs': u['drive_project_briefs_folder'] = v
        else: sys.exit('STOP: unknown key %s' % k)
        if k == 'sheet': E = rd(d + '/data/email_list.json'); E.update(sheet_id=v, sheet_url='https://docs.google.com/spreadsheets/d/%s/edit' % v); wr(d + '/data/email_list.json', E)
        if k in ('public_link', 'drive'):
            for cc, (dd, _) in H.items():
                if k == 'drive' or cc == c: P = rd(dd + '/profiles/profiles.json'); P['resume_link' if k == 'public_link' else 'drive_folder'] = v if k == 'public_link' else u['drive_folder_url']; wr(dd + '/profiles/profiles.json', P)
    sync(H, u); print('saved for %s, copied to %d hub setting file(s)' % (c, len(H)))
def add_country(root, new, cur):
    H = hubs(root); new = country(new); todo = []
    if new == G: sys.exit('STOP: give the name of a country.')
    if new in H: sys.exit('STOP: there is already a hub for ' + new)
    ap = root + '/answers.json'
    if not os.path.exists(ap): sys.exit('STOP: %s is missing. Rebuild it from the context file of an existing hub (see "example"), then run this again.' % ap)
    a = rd(ap)
    if G in H:
        if not cur or country(cur) == G: sys.exit('STOP: the general hub must get a country name first. Ask which country its saved jobs are for, then add --current <country>.')
        cur = country(cur)
        if cur == new: sys.exit('STOP: that is the same country. Nothing to add: only the general hub needs its new name, so run this with the country you want to ADD.')
        d, u = H.pop(G); nd = os.path.join(root, folder(cur)); os.rename(d, nd)
        for k in ('hubs', 'contact_by_country', 'boards_by_country', 'company_boards', 'drive_resume_folders', 'drive_cover_folders', 'drive_jd_folders', 'drive_copies', 'public_resume_links', 'email_sheets'):
            if G in u.get(k, {}): u[k][cur] = u[k].pop(G)
        old = u['hubs'][cur]['title']; u['hubs'][cur]['title'] = a['name'] + ' job hunt hub' + sfx(cur); u['country'] = cur
        if u.get('default_country') == G: u['default_country'] = cur
        page(nd, u['hubs'][cur]['title']); E = rd(nd + '/data/email_list.json'); E['sheet_title'] = 'Emails' + sfx(cur); wr(nd + '/data/email_list.json', E)
        p = open(nd + '/context/profile.md', encoding='utf-8').read(); wr(nd + '/context/profile.md', p.replace('any country (general search)', cur)); wr(nd + '/config/user.json', u); H[cur] = (nd, u)
        todo += ['RENAME artifact "%s" -> "%s" (publish with this new title; same slug)' % (old, u['hubs'][cur]['title'])] + ['RENAME Drive folder "%s" -> "%s%s"' % (n, n, sfx(cur)) for n in ('Resumes', 'Cover letters', 'Job descriptions')]
        todo += ['RENAME Google Sheet "Emails" -> "Emails%s"' % sfx(cur), 'RENAME scheduled tasks "%s job search" and "%s kit builder" -> the same names + "%s", with the new prompts from: setup.py tasks' % (a['name'], a['name'], sfx(cur))]
        a['countries'] = [cur]
    base = next(iter(H.values()))[1]; a['countries'] = [c for c in countries(a.get('countries')) if c != G] + [new]; wr(ap, a)
    n = make_user(a, [new])
    for k in ('hubs', 'contact_by_country', 'boards_by_country', 'company_boards'): base[k][new] = n[k][new]
    e = validate(a)
    if e: sys.exit('STOP: ' + '; '.join(e))
    hub_files(a, {**n, **{k: base[k] for k in SHARED if k in base}}, new, root); H = hubs(root); sync(H, base)
    todo += ['CREATE artifact "%s" from %s' % (base['hubs'][new]['title'], os.path.join(root, folder(new)))] + ['CREATE Drive folder "%s%s"' % (x, sfx(new)) for x in ('Resumes', 'Cover letters', 'Job descriptions')] + ['CREATE Google Sheet "Emails%s"' % sfx(new), 'ASK the user for a yes to each scheduled task of the new hub, then create only those: setup.py tasks', 'PUBLISH config/user.json to every other hub, so all hubs know each other']
    todo += ['COPY into the new hub anything the user has added to the context since setup (experience, projects, skills, answers)']
    print('\n'.join(todo))
def cron(minute, every, start=0):
    if every == 1: return '%d * * * *' % minute
    if every >= 24: return '%d %d * * *' % (minute, start % 24)
    return '%d %s * * *' % (minute, ','.join(str(h) for h in range(start % every, 24, every)))
def tasks(root, every=None, contacts=False, outreach=False, inbox=False, closed=False):
    H = hubs(root); T = open(os.path.join(SKILL, 'references', 'task_prompts.md'), encoding='utf-8').read(); out = []; P = dict(re.findall(r'<!-- (\w+) -->\n```\n(.*?)\n```', T, re.S))
    miss = [c for c, (d, u) in H.items() if not u['hubs'][c].get('slug')]
    if miss: sys.exit('STOP: publish the hub first and save its slug (setup.py link): ' + ', '.join(miss))
    names = list(H); n = len(names); step = max(2, 30 // max(n, 1)); u0 = H[names[0]][1]; every = int(every or u0.get('search_every_hours') or 1)
    if every not in (1, 2, 3, 4, 6, 8, 12, 24): sys.exit('STOP: --every must be 1, 2, 3, 4, 6, 8, 12 or 24 hours')
    def fill(k, c, u): return P[k].replace('<NAME>', u['name']).replace('<COUNTRY>', 'GENERAL (any country in the preferences)' if c == G else c).replace('<HUB_TITLE>', u['hubs'][c]['title']).replace('<SLUG>', u['hubs'][c]['slug'])
    for i, c in enumerate(names):
        d, u = H[c]; m = 7 + i * step
        out.append({'name': '%s job search%s' % (u['name'], sfx(c)), 'cron_expression': cron(m, every), 'prompt': fill('search', c, u)})
        out.append({'name': '%s kit builder%s' % (u['name'], sfx(c)), 'cron_expression': cron((m + 30) % 60, every), 'prompt': fill('kits', c, u)})
    if contacts:
        L = '\n'.join('- %s: slug %s' % (H[c][1]['hubs'][c]['title'], H[c][1]['hubs'][c]['slug']) for c in names)
        out.append({'name': '%s contact emails' % u0['name'], 'cron_expression': '3 */6 * * *', 'prompt': P['contacts'].replace('<NAME>', u0['name']).replace('<HUBS>', L)})
    if inbox:
        L = '\n'.join('- %s: slug %s' % (H[c][1]['hubs'][c]['title'], H[c][1]['hubs'][c]['slug']) for c in names)
        out.append({'name': '%s inbox check' % u0['name'], 'cron_expression': '4 */2 * * *', 'notifications': {'push': True}, 'prompt': P['inbox'].replace('<NAME>', u0['name']).replace('<HUBS>', L)})
    if closed:
        L = '\n'.join('- %s: slug %s' % (H[c][1]['hubs'][c]['title'], H[c][1]['hubs'][c]['slug']) for c in names)
        out.append({'name': '%s daily closed-job check' % u0['name'], 'cron_expression': '1 20 * * *', 'requires_local_device': True, 'prompt': P['closed'].replace('<NAME>', u0['name']).replace('<HUBS>', L)})
    if outreach:
        TZ = {'US': 'America/Los_Angeles', 'Canada': 'America/Toronto', 'India': 'Asia/Kolkata', 'UK': 'Europe/London', 'Europe and UK': 'Europe/London', 'Germany': 'Europe/Berlin', 'Australia': 'Australia/Sydney', 'Singapore': 'Asia/Singapore'}
        for c in names:
            o = H[c][1].get('outreach') or {}; tz = o.get('send_tz') or TZ.get(c, 'UTC'); S = o.get('send_slots') or []; t = ', '.join(S) or o.get('send_time') or '10:00'; days = o.get('send_days') or '1-5'
            m = int(t[:2]) * 60 + int(t[3:5]) - (15 if S else 8); W7 = ['', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']; a, _, b = days.partition('-')
            p = P['outreach'] if o.get('send_from') else P['outreach'].replace(' Nothing is sent before <FROM>: on an earlier day skip step 3 and only write the drafts for the first send day, so <NAME> can read them in time.', '')
            for k, v in (('<APPROVAL>', 'It sends the emails that <NAME> approved, and written ones from an earlier day: <NAME> said in chat that no approval is needed.' if o.get('approval') == 'auto' else 'It sends nothing: <NAME> presses send himself.' if o.get('approval') == 'self' else 'It sends only emails that <NAME> approved (state "approved" in the queue).'), ('<NAME>', u0['name']), ('<COUNTRY>', c), ('<HUB_TITLE>', H[c][1]['hubs'][c]['title']), ('<SLUG>', H[c][1]['hubs'][c]['slug']), ('<TIME>', t), ('<TZ>', tz), ('<DAYS>', W7[int(a)] + (' to ' + W7[int(b)] if b else '')), ('<FROM>', o.get('send_from') or '')): p = p.replace(k, v)
            out.append({'name': '%s emails%s' % (u0['name'], sfx(c)), 'cron_expression': 'CRON_TZ=%s %d %d * * %s' % (tz, m % 60, m // 60, days), 'prompt': p})
    ms = [t['cron_expression'].split()[0] for t in out]; assert len(set(ms)) == len(ms), 'two tasks share a minute'
    u0['scheduled_tasks'] = [{'name': t['name'], 'cron': t['cron_expression']} for t in out]; u0['search_every_hours'] = every; sync(H, u0)
    for c, (d, u) in H.items(): wr(d + '/config/tasks.json', {'updated': str(datetime.date.today()), 'note': 'Copy of the scheduled tasks, so another account can make the same ones. Change it in the same turn as a task.', 'tasks': [{'name': t['name'], 'cron': t['cron_expression'], 'model': u0.get('schedule_model') or 'a mid-size model', 'on': True, **({'notifications': t['notifications']} if 'notifications' in t else {}), **({'requires_computer': True} if t.get('requires_local_device') else {}), 'prompt': t['prompt']} for t in out]})
    print(json.dumps(out, indent=1, ensure_ascii=False))
def check(root):
    H = hubs(root); bad = []; warn = []
    for c, (d, u) in H.items():
        for f in ('index.html', 'context/profile.md', 'resume/main.tex', 'data/jobs.json', 'data/specs.json', 'data/jds.json', 'data/email_list.json', 'data/outreach.json', 'data/alerts.json', 'profiles/profiles.json', 'specs/Master.json', 'tools/jobhunt.py', 'tools/kit_packs.py', 'tools/kit_check.py', 'tools/ats_review.py', 'tools/runbook.md'):
            if not os.path.exists(os.path.join(d, f)): bad.append('%s: %s is missing' % (c, f))
        t = u['hubs'].get(c, {}).get('title', '')
        if len(H) > 1 and c == G: bad.append('a general hub next to country hubs: give it a country name (add-country --current)')
        if c != G and not t.endswith(' - ' + c): bad.append('%s: the title "%s" does not carry the country' % (c, t))
        if set(u['hubs']) != set(H): bad.append('%s: its settings list %s, but the hubs are %s' % (c, sorted(u['hubs']), sorted(H)))
        if re.search(r'\{\{\w+\}\}|%%[A-Z]+%%', open(d + '/context/profile.md', encoding='utf-8').read() + open(d + '/resume/main.tex', encoding='utf-8').read()): bad.append('%s: an unfilled placeholder is left' % c)
        if not u['hubs'].get(c, {}).get('slug'): warn.append('%s: hub not published yet' % c)
        if not u.get('drive_resume_folders', {}).get(c): warn.append('%s: no Drive folders saved (files stay in the hub only)' % c)
        if not u.get('email_sheets', {}).get(c): warn.append('%s: no email sheet saved' % c)
    print('\n'.join(['PROBLEM ' + b for b in bad] + ['note: ' + w for w in warn] + ['%d problem(s)' % len(bad)])); return 1 if bad else 0
def doctor():
    bad = 0
    def say(ok, n, fix='', need=True):
        nonlocal bad; bad += (not ok and need); print(('OK       ' if ok else 'MISSING  ' if need else 'optional ') + n + ('' if ok else ': ' + fix))
    say(sys.version_info >= (3, 8), 'Python 3.8 or newer', 'install Python 3')
    xl = shutil.which('xelatex'); say(bool(xl), 'xelatex (resumes)', 'install TeX Live or MiKTeX; until then compile the .tex file on overleaf.com with the XeLaTeX compiler')
    tl = shutil.which('pdflatex'); say(bool(tl), 'pdflatex (cover letters)', 'install TeX Live or MiKTeX; until then the .tex files can be compiled on overleaf.com')
    for t in ('pdfinfo', 'pdftotext'): say(bool(shutil.which(t)), t, 'install poppler (apt install poppler-utils, or brew install poppler)')
    try: import openpyxl; ok = True
    except Exception: ok = False
    say(ok, 'openpyxl (Excel tracker)', 'pip install openpyxl', False); say(bool(shutil.which('node')), 'node (Word project briefs)', 'install Node.js and: npm install docx', False)
    if xl and shutil.which('pdfinfo') and shutil.which('pdftotext'):
        t = tempfile.mkdtemp(); wr(t + '/a.json', EXAMPLE); a = EXAMPLE; u = make_user(a, [G]); hub_files(a, u, G, t); d = t + '/General'
        r = subprocess.run([sys.executable, 'tools/jobhunt.py', 'resume', 'resume/main.tex', 'specs/Master.json', 'resumes'], cwd=d, capture_output=True, text=True)
        say(r.returncode == 0, 'test resume builds to exactly 1 page', (r.stdout + r.stderr)[-400:])
    print('Ready.' if not bad else '%d thing(s) to fix.' % bad); return 1 if bad else 0
def main(v):
    if not v: print(__doc__); return 2
    opt = lambda n, d=None: v[v.index(n) + 1] if n in v and v.index(n) + 1 < len(v) else d
    c = v[0]
    if c == 'doctor': return doctor()
    if c == 'example': wr(v[1], EXAMPLE); print('wrote', v[1]); return 0
    if c == 'init': return init(v[1], v[2])
    if c == 'link': return link(v[1], v[2], v[3:])
    if c == 'add-country': return add_country(v[1], v[2], opt('--current'))
    if c == 'tasks': return tasks(v[1], opt('--every'), '--contacts' in v, '--outreach' in v, '--inbox' in v, '--closed' in v)
    if c == 'check': return check(v[1])
    print(__doc__); return 2
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
