#!/usr/bin/env python3
"""Kit check for the job-hunt skill. Run it after EVERY change, before publishing, and again on the published files.

  kit_check.py <hub folder> [--files <list.json>] [--write] [--pdf]

<hub folder> holds data/jobs.json, data/specs.json, data/jds.json (and resumes/, cover_letters/ if you have them).
--files  the hub's file list: the saved answer of list_files, or a plain JSON list of paths. Without it the local folders are used.
--write  save job.kit_check = {ok, problems, where, checked} on every job, so the hub card shows "Kit checked" or "Kit needs repair",
         and set job.hidden = true on every role not yet applied to whose resume match is under the user's limit (75% by default) (or not scored). The page does not show those.
--pdf    also open each local resume PDF and check that it is exactly 1 page and names the right employers.
Exit code 0 = every kit is ready. 1 = at least one kit needs repair: fix it, then run this again. Never finish a run on 1 without naming the kits.
"""
import json, os, re, subprocess, sys, datetime, hashlib
MIN_MATCH = 75   # default; config/user.json "min_match" wins
base = lambda p: os.path.basename(str(p or ''))
norm = lambda s: re.sub(r'[^a-z0-9]+', '', str(s).lower())
HELD = []        # skills the user has: config/user.json "skills_held"
def stale(letter):
    """A held skill that the cover letter still says he does not have."""
    out = []; letter = re.sub(r'(?i)\b(next|node|vue|nest|socket)\.(js|io)\b', r'\1\2', letter)   # the dot in Next.js must not end the sentence
    for q in re.split(r'(?<=[.!?;])\s+', letter):
        for m in re.finditer(r"(have not|haven't|never) (used|built with|worked with|shipped)([^.;]*)", q, re.I):
            if re.search(r'production|paid|in a job|on the job|large', m.group(3), re.I): continue
            items = {re.sub(r'^(the|a|an|any|yet)\s+|\s+(yet|before|so far)$', '', x.strip().lower().replace('.', '')) for x in re.split(r',|\bor\b|\band\b', m.group(3).split(' but ')[0])}
            out += [n for n in HELD if n.lower().replace('.', '') in items]
    return sorted(set(out))
def main(a):
    global MIN_MATCH, HELD
    if not a: print(__doc__); return 2
    root = a[0]; write = '--write' in a; pdf = '--pdf' in a
    rd = lambda p: json.load(open(os.path.join(root, p)))
    try: U = rd('config/user.json')
    except Exception: U = {}
    MIN_MATCH = U.get('min_match', MIN_MATCH)
    HELD = U.get('skills_held', [])
    digits_ok = U.get('cover_letter_digits_ok')
    D = rd('data/jobs.json'); S = rd('data/specs.json'); T = rd('data/jds.json')
    if '--files' in a:
        F = json.load(open(a[a.index('--files') + 1]))
        if isinstance(F, list) and F and isinstance(F[0], dict) and 'text' in F[0]: F = json.loads(F[0]['text'])
        if isinstance(F, dict): F = F['files']
        paths = {f['path'] if isinstance(f, dict) else f for f in F}
    else: paths = {f'{d}/{f}' for d in ('resumes', 'cover_letters') if os.path.isdir(os.path.join(root, d)) for f in os.listdir(os.path.join(root, d))}
    paths |= {k for k, v in (D.get('packs') or {}).items() if '--files' not in a or v in paths}   # cover letters kept in pack files (kit_packs.py)
    idx = {norm(k): k for k in S}; idx.update({norm(v['file_stem']): k for k, v in S.items() if isinstance(v, dict) and v.get('file_stem')}); today = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'); bad = []; good = moved = nokit = 0; low = 0
    for j in D['jobs']:
        st = j.get('status'); r, c = base(j.get('resume_file')), base(j.get('cover_file')); P = []
        if st in ('Closed', 'Skipped', 'Rejected'): j.pop('kit_check', None) if write else None; continue
        m = (j.get('resume_match') or {}).get('resume_match') if isinstance(j.get('resume_match'), dict) else None
        hide = st in ('New', 'Kit ready') and (m is None or m < MIN_MATCH)
        if write:
            if hide: j['hidden'] = True; j.pop('kit_check', None)
            else: j.pop('hidden', None)
        if hide: low += 1; continue
        if not r: P.append('no kit yet'); nokit += 1
        else:
            here = f'resumes/{r}' in paths and f'cover_letters/{c}' in paths
            unsponsored = D.get('visa_only') and (j.get('visa') or {}).get('level') not in ('yes', 'company')   # hidden by the visa rule
            if (unsponsored and f'resumes/{r}' not in paths) or (not here and st in ('Applied', 'Interviewing', 'Offer')):
                moved += 1
                if write: j['kit_check'] = dict(ok=True, problems=[], where='drive', checked=today)
                continue
            if f'resumes/{r}' not in paths: P.append('resume file is missing from the hub')
            if not c or f'cover_letters/{c}' not in paths: P.append('cover letter file is missing from the hub')
            if st in ('Kit ready', 'New'):
                k = idx.get(norm(re.sub(r'\.pdf$', '', r))) or idx.get(norm(re.sub(r'^.*resume_|\.pdf$', '', r, flags=re.I))); s = S.get(k)
                locked = 'do not change or rebuild' in str(j.get('notes') or '')   # set by the lock command
                if not s: P.append('resume spec is missing')
                else:
                    t = json.dumps(s, ensure_ascii=False)
                    if re.search(r'\bFormer [A-Z]|\(in progress\)|\bex-[A-Z]', t): P.append('breaks the tone or project rule')
                    if not locked and any(len(p.get('bullets', [])) != 2 for p in s.get('projects', [])): P.append('a project does not have two points')
                    if not digits_ok and re.search(r'\d', s.get('cover_letter', '')): P.append('cover letter has digits')
                    for n in stale(s.get('cover_letter', '')): P.append('cover letter says he has not used %s' % n)
                    f = os.path.join(root, 'resumes', r)
                    if pdf and os.path.exists(f):
                        n = re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', f], capture_output=True, text=True).stdout)
                        if not n or n.group(1) != '1': P.append('resume is not exactly 1 page')
                        x = subprocess.run(['pdftotext', f, '-'], capture_output=True, text=True).stdout
                        try:
                            import pypdf; seen = len(' '.join(p.extract_text() or '' for p in pypdf.PdfReader(f).pages).split())
                            if seen < 0.97 * len(x.split()): P.append('words stick together in some text readers: rebuild the resume with the current resume/main.tex')
                        except ImportError: pass   # pip install pypdf
                        for e in s['experience']:
                            if re.sub(r'\\([&%#_$])', r'\1', e['company'].split(' (')[0]) not in x: P.append('resume PDF is older than its spec (%s not in it)' % e['company'])
                for n in stale(str(j.get('yc_note') or '')): P.append('YC message says he has not used %s' % n)
                if not isinstance(T.get(j['id']), str) or len(T[j['id']]) < 200: P.append('job description is not saved')
                if not isinstance(j.get('resume_match'), dict): P.append('no resume match')
                q = j.get('ats_review')   # tools/ats_review.py, run on the finished PDF
                if not isinstance(q, dict): P.append('no ATS score')
                else:
                    f = os.path.join(root, 'resumes', r); same = q.get('file') == r and (q.get('parts') or {}).get('proof', [None])[0] == round(30 * (m or 0) / 100, 1)
                    if same and pdf and os.path.exists(f): same = q.get('text_id') == hashlib.sha256(re.sub(r'\s+', ' ', subprocess.run(['pdftotext', '-layout', f, '-'], capture_output=True, text=True).stdout).strip().encode()).hexdigest()[:16]
                    if not same: P.append('ATS score is older than the resume: run ats_review.py again')
                n = sum(1 for x in ((j.get('review') or {}).get('rows') or []) if isinstance(x, dict) and x.get('match') == 'Judge by reading')
                if n: P.append('%d posting lines still to judge by reading' % n)
                if (j.get('review') or {}).get('level') not in ('posting lines', 'posting lines (auto)'): P.append('not reviewed line by line')
        if write: j['kit_check'] = dict(ok=not P, problems=P, where='hub', checked=today)
        if P: bad.append((j.get('company'), j.get('role'), P))
        else: good += 1
    if write: json.dump(D, open(os.path.join(root, 'data/jobs.json'), 'w'), ensure_ascii=False)
    print(f'Kit check: {good} ready, {len(bad)} need repair ({nokit} with no kit), {moved} with files kept in Drive, {low} hidden (resume match under {MIN_MATCH}% or not scored)')
    for c, r, P in bad: print(f'  REPAIR {c} | {r}: ' + '; '.join(P))
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
