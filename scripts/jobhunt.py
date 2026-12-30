#!/usr/bin/env python3
"""Job hunt helper. Usage:
  jobhunt.py resume  <main.tex> <spec.json> <outdir>   -> <Prefix>_resume_<Company>.tex/.pdf (must be 1 page)
  jobhunt.py cover   <spec.json> <outdir>              -> <Prefix>_cover_letter_<Company>.tex/.pdf (no digits allowed)
  jobhunt.py tracker <jobs.json> <out.xlsx>            -> Excel tracker (Jobs, People, Run log)
  jobhunt.py mailbatch <jobs.json> <resumes_dir> <out.json> [--count N] [--job ID] [--test-to ADDR]
                                                       -> ready-to-send emails for people with a saved email + written email (sends nothing)
  jobhunt.py mailed <jobs.json> <results.json>         -> record sent / failed
  jobhunt.py mailstate <jobs.json> bounced|skip <addr ...>  -> mark bounced or do-not-contact
spec.json: {"company","summary","experience":[{"title","location","company","dates","bullets":[],"tech"}],
            "projects":[{"name","stack","bullets":[]}],"skills":[["Label","items"]],"cover_letter":"plain text paragraphs",
            "jd_keywords":["exact job title","required skills in the posting's own words"]}  (checked against the PDF text)
"headline" (optional, clean layout): "Main title | Strength | Strength", one line under the name.
What each company does comes from config/user.json "company_about": {"Company": "one short line"}, or from "about" on the job.
The clean layout prints no "tech" lines: put the tools in "skills". It needs XeLaTeX.
Optional: "public": true removes the phone number (for the shared Drive link); "file_stem": "<Prefix>_Resume" sets the file name.
Resume text fields are LaTeX (escape & % # as \\& \\% \\#). Cover letter is plain text.
"""
import sys, json, re, os, subprocess, shutil, tempfile

def safe(name): return re.sub(r'[^A-Za-z0-9]+', '_', name).strip('_')

# Who the user is: config/user.json (first one found). There is no built-in person.
CFG = {}
_here = os.path.dirname(os.path.abspath(__file__))
for _p in (os.environ.get('JOBHUNT_USER', ''), 'config/user.json', os.path.join(_here, '..', 'config', 'user.json')):
    if _p and os.path.exists(_p):
        CFG = json.load(open(_p, encoding='utf-8')); break
if len(sys.argv) > 1 and sys.argv[1] in ('resume', 'cover', 'mailbatch'):
    _miss = [k for k in ('name', 'file_prefix', 'email') if not CFG.get(k)]
    if _miss: sys.exit('STOP: config/user.json is missing or has no %s. Run setup first (references/setup.md), or set JOBHUNT_USER to its path.' % ', '.join(_miss))
CFG.setdefault('links', []); CFG.setdefault('file_prefix', 'My')
PREFIX = CFG['file_prefix']; SKILLS_H = CFG.get('skills_heading') or 'Technical Skills'
plain = lambda t: re.sub(r'\\([&%#_$])', r'\1', str(t)).replace('---', '—').replace('--', '–')   # LaTeX text as it reads on the page

def pdflatex(tex_path, outdir, engine='pdflatex'):
    tmp = tempfile.mkdtemp(); src = shutil.copy(tex_path, tmp)   # an empty folder of its own: TeX refuses to run inside a very large one
    if not shutil.which(engine): sys.exit('LaTeX failed: %s is not installed on this machine' % engine)
    for _ in range(2):
        r = subprocess.run([engine, '-interaction=nonstopmode', os.path.basename(src)], cwd=tmp, capture_output=True, text=True, errors='replace')
        if engine == 'xelatex': break   # the clean layout has no cross references: one pass is enough
    pdf = os.path.join(tmp, os.path.basename(tex_path)[:-4] + '.pdf')
    if not os.path.exists(pdf):
        print((r.stdout + r.stderr)[-2500:]); sys.exit('LaTeX failed')
    out = os.path.join(outdir, os.path.basename(pdf)); shutil.copy(pdf, out); shutil.rmtree(tmp, ignore_errors=True)
    pages = int(re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', out], capture_output=True, text=True).stdout).group(1))
    return out, pages

nobold = lambda t: re.sub(r'\\textbf\{((?:[^{}]|\{[^{}]*\})*)\}', r'\1', str(t))
STEPS = [('1.07', '8pt', '5pt'), ('1.03', '7pt', '4pt'), ('1.0', '6pt', '3pt')]   # spacing only; the text size never changes

def clean_body(s, spec):
    """The text of a resume in the clean layout (a template that has \\cvjob)."""
    about = CFG.get('company_about') or {}
    head = s[:s.index('%-----------SUMMARY-----------')]; tail = s[s.index('%-----------EDUCATION-----------'):]
    edu, end = tail[:tail.rindex(r'\end{document}')].rstrip(), r'\end{document}' + '\n'
    hl = spec.get('headline')
    head = head.replace('%-----------HEADLINE-----------', r'{\fontsize{11}{13}\selectfont\textbf{%s}}\\[1pt]' % hl if hl else '%')
    items = lambda L: [r'\begin{itemize}'] + [r'\item ' + nobold(b) for b in L] + [r'\end{itemize}']
    o = ['%-----------EXPERIENCE-----------', r'\section{Experience}']
    for i, e in enumerate(spec['experience']):
        if i: o += [r'\vspace{\cvjobgap}']
        o += [r'\cvjob{%s}{%s}{%s}{%s}{%s}' % (e['company'], e.get('about') or about.get(plain(e['company']), ''), e['location'], e['title'], e['dates'])] + items(e['bullets'])
    blocks = {'experience': o + [''], 'projects': [], 'education': [edu, '']}
    if spec.get('projects'):
        o = [r'\section{Projects}']
        if all(len(p['bullets']) == 1 for p in spec['projects']):   # one point each: name and point on one line
            o += [r'\begin{itemize}'] + [r'\item \textbf{%s}, %s' % (p['name'], nobold(p['bullets'][0])) for p in spec['projects']] + [r'\end{itemize}']
        else:
            for i, p in enumerate(spec['projects']):
                if i: o += [r'\vspace{\cvjobgap}']
                o += [r'\cvproject{%s}{%s}' % (p['name'], p.get('stack', ''))] + items(p['bullets'])
        blocks['projects'] = o + ['']
    blocks['skills'] = ['%-----------SKILLS-----------', r'\section{%s}' % SKILLS_H] + [r'\cvskill{%s}{%s}' % (a, b) for a, b in spec['skills']] + ['']
    default = ['experience', 'projects', 'skills', 'education']
    order = [x for x in (spec.get('section_order') or default) if x in blocks]; order += [x for x in default if x not in order]
    body = ['%-----------SUMMARY-----------', r'\section{Summary}', nobold(spec['summary']), '']
    for n in order: body += blocks[n]
    body = re.sub(r'(?<!-)--(?!-)', '–', '\n'.join(body))   # a real dash: the typed -- would lose the space after it
    if hl: head = head.replace(hl, hl.replace(' ', r'\cvsp ')) if r'\newcommand{\cvsp}' in head else head
    return head + body + '\n' + end

def public_copy(tex):   # copy for a public link: no phone number
    return re.sub(r'\n[ \t]*\+?(?:[\d() \-]|\\cvsp\b){8,}[ \t]*(\$\|\$|\|)(?:\\cvsp)?%?[ \t]*\n', '\n', tex, count=1)  # the phone line, any country

def check_tgt(tex):
    if r'\tgt{' in tex.split(r'\begin{document}')[1]:
        sys.exit('STOP: spec uses \\tgt{} target numbers. Only measured numbers go on a resume.')

def clean_resume(s, spec, outdir):
    tex = clean_body(s, spec); check_tgt(tex)
    if spec.get('public'): tex = public_copy(tex)
    os.makedirs(outdir, exist_ok=True)
    tp = os.path.join(outdir, (spec.get('file_stem') or PREFIX + '_resume_%s' % safe(spec['company'])) + '.tex')
    for st, sec, job in STEPS:
        t = tex
        for k, v in (('cvstretch', st), ('cvsecgap', sec), ('cvjobgap', job)): t = re.sub(r'(\\newcommand\{\\%s\})\{[^}]*\}' % k, lambda m: m[1] + '{' + v + '}', t, count=1)
        open(tp, 'w', encoding='utf-8').write(t); pdf, pages = pdflatex(tp, outdir, 'xelatex')
        if pages == 1: break
    return pdf, pages

def resume(main, spec_path, outdir):
    s = open(main, encoding='utf-8').read(); spec = json.load(open(spec_path, encoding='utf-8'))
    if r'\cvjob' in s:   # the clean layout; the code under it is for a hub that still has the older template
        if 'interwordspaceshaping=2' not in s: print('WARN: resume/main.tex is older than the skill: words can stick together in some text readers. Copy the lines with \\cvsp and \\cvspaces from assets/main.tex.')
        return read_back(spec, *clean_resume(s, spec, outdir))
    head = s[:s.index('%-----------SUMMARY-----------')]
    tail = s[s.index('%-----------EDUCATION-----------'):]
    edu, end = tail[:tail.rindex(r'\end{document}')].rstrip(), r'\end{document}' + '\n'
    summ = ['%-----------SUMMARY-----------', r'\section{Summary}', r'\resumeSubHeadingListStart', r'  \item',
            r'    \small{' + spec['summary'] + '}', r'    \vspace{-8pt}', r'\resumeSubHeadingListEnd', r'\vspace{-8pt}', '']
    o = ['%-----------EXPERIENCE-----------', r'\section{Experience}', r'\resumeSubHeadingListStart']
    for e in spec['experience']:
        o += [r'  \resumeSubheading', '    {%s}{%s}' % (e['title'], e['location']),
              r'    {\textnormal{%s}}{\textnormal{%s}}' % (e['company'], e['dates']), r'    \resumeItemListStart']
        o += [r'        \resumeItem{%s}' % b for b in e['bullets']]
        o += [r'    \resumeItemListEnd']
        if e.get('tech'): o += [r'    \textbf{%s:} ' % (CFG.get('tech_label') or 'Tech') + e['tech']]
        o += [r'  \vspace{-2pt}']
    o += [r'\resumeSubHeadingListEnd', r'\vspace{-12pt}', '']
    blocks = {'experience': o, 'projects': [], 'education': [edu, '']}
    if spec.get('projects'):
        o = [r'\section{Projects}', r'\vspace{0pt}', r'\resumeSubHeadingListStart']
        for i, p in enumerate(spec['projects']):
            if i: o += [r'  \vspace{4pt}']
            o += [r'  \resumeSubheading', '    {%s}' % p['name'], '    {}', r'    {\textnormal{%s}}' % p['stack'], '    {}',
                  r'    \resumeItemListStart'] + [r'        \resumeItem{%s}' % b for b in p['bullets']] + [r'    \resumeItemListEnd']
        o += [r'\resumeSubHeadingListEnd', r'\vspace{-12pt}', '']
        blocks['projects'] = o
    o = ['%-----------TECHNICAL SKILLS-----------', r'\section{%s}' % SKILLS_H, r'\vspace{-2pt}',
         r'\begin{itemize}[leftmargin=*, itemsep=2pt, topsep=2pt, parsep=0pt]', r'  \small']
    o += [r'  \item \textbf{%s}: %s' % (a, b) for a, b in spec['skills']]
    o += [r'\end{itemize}', r'\vspace{-12pt}', '']
    blocks['skills'] = o
    # section_order: sections after the Summary, most important for this job first.
    # Default is experience, projects, skills, education. The Summary always stays on top.
    default = ['experience', 'projects', 'skills', 'education']
    order = [x for x in (spec.get('section_order') or default) if x in blocks]
    order += [x for x in default if x not in order]
    body = list(summ)
    for k, name in enumerate(order):
        body += blocks[name]
        if name == 'education' and k < len(order) - 1: body += [r'\vspace{-6pt}', '']
    tex = head + '\n'.join(body) + '\n' + end
    if spec.get('public'): tex = public_copy(tex)
    check_tgt(tex)
    os.makedirs(outdir, exist_ok=True)
    tp = os.path.join(outdir, (spec.get('file_stem') or PREFIX + '_resume_%s' % safe(spec['company'])) + '.tex'); open(tp, 'w', encoding='utf-8').write(tex)
    read_back(spec, *pdflatex(tp, outdir))

def stuck_words(pdf):
    """Some text readers find words only when the PDF holds real space characters. Returns (words seen, words there), or None without pypdf."""
    try: import pypdf
    except ImportError: return None
    there = len(subprocess.run(['pdftotext', pdf, '-'], capture_output=True, text=True).stdout.split())
    return len(' '.join(p.extract_text() or '' for p in pypdf.PdfReader(pdf).pages).split()), there

def read_back(spec, pdf, pages):
    print(pdf, 'pages:', pages)
    if pages != 1: sys.exit('STOP: resume is %d pages. Cut text until it is exactly 1 page.' % pages)
    # ATS read-back: what a parser extracts from the PDF
    txt = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout
    flat = re.sub(r'\s+', ' ', txt).lower()
    need = ['Summary', 'Experience', SKILLS_H, 'Education', CFG['email']] + \
           [plain(e['company']) for e in spec['experience']] + [plain(e['title']) for e in spec['experience']]
    bad = [n for n in need if n.lower() not in flat]
    if bad: sys.exit('STOP: these did not survive text extraction (ATS would miss them): %s' % bad)
    w = stuck_words(pdf)
    if w is None: print('WARN: words were not checked with a second text reader. Run: pip install pypdf')
    elif w[0] < 0.97 * w[1]: sys.exit('STOP: words stick together in some text readers (%d of %d seen). resume/main.tex must have \\cvsp and \\cvspaces from the skill template.' % w)
    lost = [w for e in spec['experience'] for w in map(str.strip, plain(e.get('tech') or '').split(',')) if w and w.lower() not in flat]
    if lost: print('WARN: tools named in "tech" but not on the page (put the true and useful ones in the skills section):', ', '.join(dict.fromkeys(lost)))
    for e in spec['experience']:
        if not 1 <= len(e['bullets']) <= 6: print('WARN: %s has %d bullets (aim for 3 to 5 in the main jobs, 1 to 2 in older ones)' % (e['company'], len(e['bullets'])))
    kws = spec.get('jd_keywords', [])
    if kws:
        miss = [k for k in kws if k.lower() not in flat]
        print('JD keywords found: %d of %d' % (len(kws) - len(miss), len(kws)))
        if miss: print('Missing (add ONLY if true for the user, else list as a gap):', ', '.join(miss))
    else: print('WARN: no jd_keywords in spec; add the posting\'s required skills and exact job title')

COVER = r'''\documentclass[PAPER,11pt]{article}
\usepackage[margin=1in]{geometry}
\usepackage[hidelinks]{hyperref}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage{parskip}
\pagestyle{empty}
\input{glyphtounicode}
\pdfgentounicode=1
\begin{document}
\begin{center}
COVERHEAD
\end{center}
\vspace{6pt}
BODY
\end{document}
'''
def tex_escape(t):
    for a, b in [('\\', r'\textbackslash{}'), ('&', r'\&'), ('%', r'\%'), ('#', r'\#'), ('_', r'\_'), ('$', r'\$')]:
        t = t.replace(a, b)
    return t

def cover_head(t):
    t = t.replace('PAPER', CFG.get('paper') or 'a4paper', 1)
    parts = ['\\href{mailto:%s}{%s}' % (CFG['email'], tex_escape(CFG['email']))] + ['\\href{%s}{%s}' % (u, n) for n, u in CFG['links']]
    return t.replace('COVERHEAD', '{\\LARGE \\textbf{%s}}\\\\[4pt]\n' % tex_escape(CFG['name']) + ' $|$\n'.join(parts))

def cover(spec_path, outdir):
    spec = json.load(open(spec_path, encoding='utf-8')); text = spec['cover_letter'].strip()
    if not CFG.get('cover_letter_digits_ok') and re.search(r'\d', text): sys.exit('STOP: cover letter contains digits. Rule: no numbers in cover letters.')
    body = '\n\n'.join(tex_escape(p.strip()) for p in text.split('\n\n'))
    os.makedirs(outdir, exist_ok=True)
    tp = os.path.join(outdir, PREFIX + '_cover_letter_%s.tex' % safe(spec['company']))
    open(tp, 'w', encoding='utf-8').write(cover_head(COVER).replace('BODY', body))
    pdf, pages = pdflatex(tp, outdir); print(pdf, 'pages:', pages)
    if pages != 1: sys.exit('STOP: cover letter must be 1 page.')

def tracker(jobs_path, out):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    data = json.load(open(jobs_path)); jobs = data['jobs']
    wb = Workbook()
    def sheet(ws, headers, rows, widths):
        ws.append(headers)
        for r in rows: ws.append(r)
        for c in ws[1]:
            c.font = Font(bold=True, color='FFFFFF'); c.fill = PatternFill('solid', start_color='1F3A5F')
        for i, w in enumerate(widths, 1): ws.column_dimensions[get_column_letter(i)].width = w
        for row in ws.iter_rows(min_row=2):
            for c in row:
                c.alignment = Alignment(wrap_text=True, vertical='top')
                if isinstance(c.value, str) and c.value.startswith('http'): c.hyperlink = c.value; c.font = Font(color='0563C1', underline='single')
        ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
    ws = wb.active; ws.title = 'Jobs'
    sheet(ws, ['ID', 'Found', 'Company', 'Role', 'Location', 'Pay', 'Source', 'Match (0-100)', 'Why it fits', 'Gaps / watch-outs',
               'Status', 'Job link', 'Resume file', 'Cover letter file', 'Applied on', 'Notes'],
          [[j['id'], j.get('found', ''), j['company'], j['role'], j.get('location', ''), j.get('pay', ''), j.get('source', ''),
            j.get('match', ''), j.get('why', ''), j.get('gaps', ''), j.get('status', 'New'), j.get('url', ''),
            j.get('resume_file', ''), j.get('cover_file', ''), j.get('applied_on', ''), j.get('notes', '')] for j in jobs],
          [16, 12, 18, 30, 20, 18, 14, 10, 45, 40, 12, 40, 34, 36, 12, 30])
    ws2 = wb.create_sheet('People')
    rows = []
    for j in jobs:
        for p in j.get('people', []):
            rows.append([j['company'], j['role'], p['name'], p.get('title', ''), p.get('linkedin', ''), p.get('linkedin_verified', ''),
                         p.get('email', ''), p.get('note', ''), p.get('message', ''), p.get('contacted_on', ''),
                         p.get('email_source', ''), p.get('email_status', ''), p.get('emailed_on', ''), p.get('email_state', '')])
    sheet(ws2, ['Company', 'Role', 'Name', 'Title', 'LinkedIn', 'Link type', 'Email', 'Why this person',
                'Connection note', 'Contacted on', 'Email source', 'Email status', 'Emailed on', 'Email state'], rows, [18, 28, 22, 18, 46, 14, 26, 34, 70, 12, 12, 14, 12, 14])
    ws3 = wb.create_sheet('Run log')
    sheet(ws3, ['When (UTC)', 'Boards checked', 'New jobs', 'Notes'],
          [[r['when'], r.get('boards', ''), r.get('new', 0), r.get('notes', '')] for r in data.get('runs', [])], [20, 60, 10, 70])
    wb.save(out); print(out, len(jobs), 'jobs')

# ---------------- outreach emails (prepare and record only; nothing is sent here) ----------------
EMAIL_RX = re.compile(r'^[A-Za-z0-9._%+\-]+@[A-Za-z0-9\-]+(\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,}$')
PERSONAL = ('gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'icloud.com', 'proton.me', 'protonmail.com', 'aol.com')

def _sha(path):
    import hashlib
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''): h.update(chunk)
    return h.hexdigest()

def mailbatch(jobs_path, resumes_dir, out, count=25, job=None, test_to=None):
    """Pick people who have a saved email plus a written email, and render one ready-to-send entry each."""
    d = json.load(open(jobs_path)); done = set(); per_co = {}
    for j in d['jobs']:
        for p in j.get('people', []):
            if p.get('emailed_on') and p.get('email'):
                done.add(p['email'].lower()); per_co[j['company']] = per_co.get(j['company'], 0) + 1
    emails, skipped = [], []
    cand = sorted(d['jobs'], key=lambda j: -(j.get('match') or 0))
    for j in cand:
        if job and j['id'] != job: continue
        if j.get('status') in ('Closed', 'Rejected', 'Skipped') or j.get('link_state') == '404': continue
        for p in j.get('people', []):
            if len(emails) >= (1 if test_to else count): break
            e = (p.get('email') or '').strip()
            if not e or p.get('emailed_on'): continue
            why = None
            if not EMAIL_RX.match(e): why = 'bad email address'
            elif e.split('@')[1].lower() in PERSONAL: why = 'personal address, not a work email'
            elif p.get('email_state') in ('bounced', 'do not contact'): why = p['email_state']
            elif p.get('email_source') == 'apollo' and 'verif' not in (p.get('email_status') or '').lower(): why = 'Apollo email not marked verified'
            elif e.lower() in done: why = 'already emailed'
            elif per_co.get(j['company'], 0) >= 4: why = 'already 4 people emailed at this company'
            elif not p.get('email_subject') or not p.get('email_body'): why = 'no email text written yet'
            elif re.search(r'\[[^\]]*\]|\{[A-Za-z_ ]+\}', p['email_subject'] + p['email_body']): why = 'unfilled [bracket] or {placeholder} in the text'
            if why: skipped.append({'job': j['id'], 'person': p['name'], 'email': e, 'problem': why}); continue
            f = j.get('resume_file') or PREFIX + '_Resume.pdf'
            path = os.path.abspath(os.path.join(resumes_dir, f))
            if not os.path.exists(path): skipped.append({'job': j['id'], 'person': p['name'], 'email': e, 'problem': 'resume file missing: ' + f}); continue
            done.add(e.lower()); per_co[j['company']] = per_co.get(j['company'], 0) + 1
            emails.append({'job_id': j['id'], 'company': j['company'], 'role': j['role'], 'person': p['name'], 'to': test_to or e,
                           'subject': p['email_subject'], 'body': p['email_body'], 'attachment_ref': 'sha256:%s:%s' % (_sha(path), path),
                           'attachment_name': f, 'test': bool(test_to)})
    json.dump({'count': len(emails), 'emails': emails, 'skipped': skipped}, open(out, 'w'), indent=1, ensure_ascii=False)
    print('%d emails written to %s; %d skipped' % (len(emails), out, len(skipped)))
    for x in skipped[:12]: print('  skipped', x['person'], x['email'], '-', x['problem'])

def mailed(jobs_path, results_path):
    """results.json: [{job_id, person, to, status: sent|failed, message_id|error, test?}]"""
    import datetime
    d = json.load(open(jobs_path)); res = json.load(open(results_path)); ok = bad = 0
    idx = {(j['id'], p['name']): p for j in d['jobs'] for p in j.get('people', [])}
    for x in res:
        if x.get('test'): continue
        p = idx.get((x.get('job_id'), x.get('person')))
        if not p or (p.get('email') or '').lower() != str(x.get('to', '')).lower(): print('not recorded (no match):', x.get('person')); continue
        if x.get('status') == 'sent':
            p['emailed_on'] = datetime.date.today().isoformat(); p['email_result'] = x.get('message_id', 'sent'); p['contacted_on'] = p.get('contacted_on') or p['emailed_on']; ok += 1
        else: p['email_result'] = 'failed: ' + str(x.get('error', ''))[:200]; bad += 1
    json.dump(d, open(jobs_path, 'w'), indent=1); print('recorded %d sent and %d failed' % (ok, bad))

def mailstate(jobs_path, state, addrs):
    """state: bounced | skip (do not contact). Applies to every saved person with that address."""
    d = json.load(open(jobs_path)); n = 0; want = {a.lower() for a in addrs}
    for j in d['jobs']:
        for p in j.get('people', []):
            if (p.get('email') or '').lower() in want: p['email_state'] = 'bounced' if state == 'bounced' else 'do not contact'; n += 1
    json.dump(d, open(jobs_path, 'w'), indent=1); print('updated %d people' % n)

if __name__ == '__main__':
    a = sys.argv
    if len(a) < 2: sys.exit(__doc__)
    def _opt(name, default=None):
        return a[a.index(name) + 1] if name in a else default
    {'resume': lambda: resume(a[2], a[3], a[4]), 'cover': lambda: cover(a[2], a[3]), 'tracker': lambda: tracker(a[2], a[3]),
     'mailbatch': lambda: mailbatch(a[2], a[3], a[4], int(_opt('--count', 25)), _opt('--job'), _opt('--test-to')),
     'mailed': lambda: mailed(a[2], a[3]), 'mailstate': lambda: mailstate(a[2], a[3], a[4:])}[a[1]]()
