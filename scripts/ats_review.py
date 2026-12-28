#!/usr/bin/env python3
"""ATS review for the job-hunt skill: reads the finished resume PDF the way hiring software does and gives one exact score.

  ats_review.py <hub folder> <job id | all> [--write] [--pdf <file>]

<hub folder> holds data/, config/user.json, context/profile.md and resumes/. Run it after every build, on the PDF, never on the spec.
The same PDF and the same saved posting always give the same number. Nobody types or adjusts it by hand.

Score out of 100 = four parts:
  reads    20  the PDF opens as clean text, is 1 page, has the standard headings, the right email and phone, and every employer, title and date
  words    40  the posting's own skill words that are printed on the resume (must-have and duty lines count 2, nice-to-have 1)
  proof    30  the resume match (weighted posting lines the resume proves) x 0.30
  title    10  the words of the job title found in the summary or the job titles
A posting that names no known skill word has no "words" part: the other three are scaled to 100 and `thin` is true.

Printed and saved with it: `add` = words the user really has that the resume does not print (put them in, then run again),
`gaps` = words that are not in the user's list of held skills (`skills_held` in config/user.json; never put them in), `fix` = what is wrong with the file itself.
This is our own fixed test. No employer publishes its software's score, so never call it the score a company will see.
--write saves ats_review on the job: {score, parts, words_found, add, gaps, fix, thin, file, text_id, checked, version}.
"""
import datetime, hashlib, json, os, re, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posting_lines as PL
from vocab import V
VERSION = 1
NOT_WORDS = {'5+ years', '3+ years', 'PhD', 'US citizen/clearance', 'Startup', 'Customer-Facing'}   # conditions and traits, not skill words
LEVEL = set('a an and the of for in at to with or on i ii iii iv v 1 2 3 junior jr senior sr mid level entry early career new grad graduate associate staff lead principal intern program programme 2026 2027 full time remote hybrid us uk eu india'.split())
WEAK = re.compile(r'(?i)^(worked (on|with)|helped|assisted|responsible for|participated)\b')   # openers that hide what the user did
norm = lambda s: re.sub(r'[^a-z0-9]+', '', str(s).lower())
flat = lambda s: re.sub(r'\s+', ' ', re.sub(r'[\u2010-\u2015]', '-', s)).lower()
plain = lambda s: re.sub(r'\s+', ' ', re.sub(r'\\textbf\{([^}]*)\}', r'\1', s).replace('\\&', '&').replace('\\', '').replace('--', '-')).strip()
text_id = lambda t: hashlib.sha256(re.sub(r'\s+', ' ', t).strip().encode()).hexdigest()[:16]   # of the words on the page, so a rebuild with the same text keeps its score
def spec_for(j, S):
    idx = {norm(k): k for k in S}; idx.update({norm(v['file_stem']): k for k, v in S.items() if isinstance(v, dict) and v.get('file_stem')})
    r = re.sub(r'\.pdf$', '', os.path.basename(j.get('resume_file') or ''))
    for k in (norm(r), norm(re.sub(r'^.*resume_', '', r, flags=re.I))):
        if k and k in idx: return S[idx[k]]
def words_of(text, review_rows=()):
    """{skill word: weight} from the lines of the saved posting plus the reviewed requirement lines; place, visa and years are not skill words."""
    rows = PL.parse(text)
    if len(rows) < 8: rows = PL.parse(text, True)
    rows = rows + [('nice' if str(x.get('weight')).lower() == 'meaningful' else 'req', str(x.get('requirement') or '')) for x in review_rows if isinstance(x, dict)]
    out = {}
    for k, x in rows:
        for n, rx in V:
            if n not in NOT_WORDS and re.search(rx, x, re.I): out[n] = max(out.get(n, 0), 1 if k == 'nice' else 2)
    return out
def review(pdf, j, spec, posting, user, profile):
    t = subprocess.run(['pdftotext', '-layout', pdf, '-'], capture_output=True, text=True).stdout; f = flat(t); fix = []; got = 0
    m = re.search(r'Pages:\s+(\d+)', subprocess.run(['pdfinfo', pdf], capture_output=True, text=True).stdout); pages = int(m.group(1)) if m else 0
    if len(f.split()) >= 200 and '\ufffd' not in t and '(cid:' not in t: got += 4
    else: fix.append('the text does not come out clean: a parser would lose words')
    if pages == 1: got += 4
    else: fix.append('the resume has %d pages, not 1' % pages)
    for h in ('summary', 'experience', 'skills', 'education'):
        if re.search(r'(?im)^\s*[\w &]*\b%s\b[\w &]*$' % h, t): got += 1
        else: fix.append('heading not found: ' + h)
    head = f[:400]
    if not user.get('email') or user['email'].lower() in head: got += 2
    else: fix.append('email missing at the top: ' + user['email'])
    ph = re.sub(r'\D', '', str(user.get('phone') or ''))
    if not ph or ph[-10:] in re.sub(r'\D', '', head): got += 2
    else: fix.append('phone number missing at the top')
    want = [plain(e.get(k, '')) for e in (spec or {}).get('experience', []) for k in ('company', 'title', 'dates')]
    lost = [w for w in dict.fromkeys(want) if flat(w).strip() not in f]
    if want: got += 4 * (len(set(want)) - len(lost)) / len(set(want))
    if not want: fix.append('no saved resume text to compare the jobs with')
    fix += ['not readable: ' + w for w in lost]
    parts = {'reads': [round(got, 1), 20]}
    W = words_of(posting, ((j.get('review') or {}).get('rows') or []) if isinstance(j.get('review'), dict) else []); held = {n: h for n, r, h in PL.held_words(profile, user)}; rx = dict(V)
    on = [n for n in W if re.search(rx[n], f, re.I)]; off = [n for n in W if n not in on]
    if W: parts['words'] = [round(40 * sum(W[n] for n in on) / sum(W.values()), 1), 40]
    rm = (j.get('resume_match') or {}).get('resume_match') if isinstance(j.get('resume_match'), dict) else None
    if rm is None: raise ValueError('no resume match yet: run resume_match.py first')
    parts['proof'] = [round(30 * rm / 100, 1), 30]
    tw = [w for w in re.findall(r"[a-z+#.]+", re.split(r'\s[-–|]\s|\(|,', str(j.get('role') or '').lower())[0]) if w.strip('.') and w not in LEVEL]
    tw = list(dict.fromkeys(tw)) or ['engineer']; top = flat(plain((spec or {}).get('summary', '')) + ' ' + ' '.join(plain(e.get('title', '')) for e in (spec or {}).get('experience', [])))
    hit = [w for w in tw if re.search(r'(?<![a-z])' + re.escape(w), top)]
    parts['title'] = [round(10 * len(hit) / len(tw), 1), 10]
    if len(hit) < len(tw): fix.append('job title words not in the summary: ' + ', '.join(w for w in tw if w not in hit))
    for e in (spec or {}).get('experience', []):
        bl = e.get('bullets') or []; num = [bool(re.search(r'\\textbf\{[^}]*\d', b)) for b in bl]
        fix += ['weak first words: ' + ' '.join(plain(b).split()[:6]) for b in bl if WEAK.search(plain(b))]
        if any(num) and not num[0]: fix.append('%s: put a point with a measured result first' % plain(e.get('company', '')))
    score = round(100 * sum(a for a, b in parts.values()) / sum(b for a, b in parts.values()))
    return dict(score=score, parts=parts, words_found=on, add=[n for n in off if held.get(n)], gaps=[n for n in off if not held.get(n)], fix=fix, thin=not W,
                file=os.path.basename(pdf), text_id=text_id(t), checked=datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d'), version=VERSION)
def main(a):
    if len(a) < 2: print(__doc__); return 2
    write = '--write' in a; pdf = a[a.index('--pdf') + 1] if '--pdf' in a else None; root, which = a[0], a[1]
    rd = lambda p: json.load(open(os.path.join(root, p), encoding='utf-8'))
    J, S, T, U = rd('data/jobs.json'), rd('data/specs.json'), rd('data/jds.json'), rd('config/user.json')
    prof = open(os.path.join(root, 'context/profile.md'), encoding='utf-8').read(); n = 0; bad = []
    for j in J['jobs']:
        if which != 'all' and j.get('id') != which: continue
        if which == 'all' and (j.get('status') not in ('New', 'Kit ready') or not j.get('resume_file')): continue
        p = pdf or os.path.join(root, 'resumes', os.path.basename(j.get('resume_file') or ''))
        name = '%s | %s' % (j.get('company'), j.get('role'))
        if which == 'all' and j.get('hidden') and not os.path.isfile(p): continue
        if not os.path.isfile(p): bad.append(name + ': the resume PDF is not in this folder'); continue
        if not isinstance(T.get(j['id']), str): bad.append(name + ': the posting text is not saved'); continue
        try: r = review(p, j, spec_for(j, S), T[j['id']], U, prof)
        except ValueError as e: bad.append(name + ': ' + str(e)); continue
        n += 1
        print('%s | ATS score %d/100 | ' % (name, r['score']) + ' + '.join('%s %g/%d' % (k, x, y) for k, (x, y) in r['parts'].items()))
        if which != 'all':
            for k in ('add', 'gaps', 'fix'): print('  %s: %s' % (k, ', '.join(r[k]) or 'none'))
        if write: j['ats_review'] = r
    for b in bad: print('  NOT SCORED ' + b)
    if write: json.dump(J, open(os.path.join(root, 'data/jobs.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    print('%d resume(s) reviewed%s, %d not scored' % (n, ', saved' if write else '', len(bad)))
    return 1 if bad else 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
