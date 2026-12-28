#!/usr/bin/env python3
"""Resume match for the job-hunt skill.

  resume_match.py <jobs.json> <specs.json> <jds.json> [job id | all] [--write]

Run it on a hub folder: config/user.json and context/profile.md are read from next to data/.
For each job it builds one row per duty and requirement line of the saved posting
(posting_lines.py), judges each row against the resume spec, and prints:
resume match %, true fit %, what is held but not shown, what sits only in the
skills line, and the true gaps. With --write it saves review.rows, review.level
"posting lines (auto)" and resume_match on the job (jobs whose review.level is
already "posting lines" are only re-scored, never overwritten).
Weights: critical 3, high 2, other 1. Credit: 1 when a point or the summary proves
the row, 0.7 when only the skills line has it, 0.4 for Partial, 0 for Missing.
"""
import json, re, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import posting_lines as PL
W = {'critical': 3, 'high': 2, 'meaningful': 1}
BLOCK = [(r"not able to consider candidates who[^.]*sponsorship|do(es)? not sponsor(?! a move)|cannot sponsor|sponsorship is not available|no sponsorships? available|not (able|in a position) to sponsor|unable to sponsor", 'The posting says no visa sponsorship'),
         (r"ITAR obligations|sponsorship for an export license|CJIS clearance|security clearance (is )?required|must be a U\.?S\.? citizen", 'The posting has a citizenship, export-control or clearance condition')]
def norm(s): return re.sub(r'[^a-z0-9]+', '', s.lower())
def spec_for(j, S):
    idx = {norm(k): k for k in S}
    for k in (j.get('resume_file') or '', j.get('company') or ''):
        k = norm(re.sub(r'^.*resume_|\.pdf$', '', k))
        if k in idx: return S[idx[k]]
def score_rows(rows, text=''):
    tot = sh = fit = 0; ns = []; so = set(); gaps = []
    for x in rows:
        w = W.get(str(x.get('weight')).lower())
        if not w: continue
        m = str(x.get('match') or ''); tot += w
        if 'credit' in x:  # hand-judged rows may carry no 'fit': take it from the match word
            c = x['credit'] or 0
            f = x['fit'] if 'fit' in x else max(c, 1 if m.startswith(('Strong', 'Held')) else 0.4 if m.startswith('Partial') else 0)
        elif m:
            f = 1 if m.startswith(('Strong', 'Held')) else 0.4 if m.startswith('Partial') else 0
            on = x.get('on_resume', f > 0)
            c = f * (0.7 if x.get('shown_in') == 'skills' else 1) if on else 0
        else:  # old keyword rows: held / on_resume
            f = 1 if x.get('held') else 0; c = f if x.get('on_resume') else 0
        sh += w * c; fit += w * f
        so.update(x.get('skills_only', [])); ns += x.get('not_shown', []); gaps += x.get('missing_terms', [])
        name = str(x.get('requirement'))[:70]
        if f > 0 and c == 0 and not x.get('terms'): ns.append(name)
        if f == 0 and not x.get('missing_terms'): gaps.append(name)
    u = lambda a: list(dict.fromkeys(a))
    return dict(resume_match=round(100 * sh / tot) if tot else 0, true_fit=round(100 * fit / tot) if tot else 0,
                requirements=sum(1 for x in rows if W.get(str(x.get('weight')).lower())), held_not_shown=u(ns),
                skills_line_only=sorted(so), true_gaps=u(gaps), blocked=[m for rx, m in BLOCK if re.search(rx, text, re.I)])
def main(a):
    if len(a) < 3: print(__doc__); return 2
    write = '--write' in a; a = [x for x in a if x != '--write']
    J = json.load(open(a[0])); S = json.load(open(a[1])); D = json.load(open(a[2])); which = a[3] if len(a) > 3 else 'all'
    jobs = J['jobs'] if isinstance(J, dict) else J; n = 0
    root = os.path.join(os.path.dirname(os.path.abspath(a[0])), '..')
    def rd(p, js=True):
        p = os.path.join(root, p)
        if not os.path.exists(p): return None
        return json.load(open(p, encoding='utf-8')) if js else open(p, encoding='utf-8').read()
    user, prof, rules = rd('config/user.json') or {}, rd('context/profile.md', False) or '', rd('config/match_rules.json') or []
    if not prof: sys.exit('STOP: context/profile.md was not found next to the data folder, so nothing can be judged.')
    for j in jobs:
        if which != 'all' and j.get('id') != which and norm(j.get('company', '')) != norm(which): continue
        if j.get('status') in ('Closed', 'Skipped', 'Rejected'): continue
        sp = spec_for(j, S); t = D.get(j.get('id')); rv = j.get('review') if isinstance(j.get('review'), dict) else {}
        if not sp: print(f"{j.get('company')}: no resume spec yet"); continue
        if rv.get('level') == 'posting lines' and isinstance(rv.get('rows'), list): rows = rv['rows']; lvl = 'posting lines'
        elif isinstance(t, str): rows = PL.review(t, sp, prof, user, rules); lvl = 'posting lines (auto)'
        else: print(f"{j.get('company')}: no saved posting text"); continue
        r = score_rows(rows, (t if isinstance(t, str) else '') + ' ' + str(j.get('gaps') or '')); n += 1; todo = sum(1 for x in rows if x.get('match') == 'Judge by reading')
        print(f"{j.get('company')} | {j.get('role')} | role fit {j.get('match')} | resume match {r['resume_match']}% | true fit {r['true_fit']}% | rows {r['requirements']} | {lvl}" + (f" | {todo} lines still to judge by reading, the number is not final" if todo else ''))
        if which != 'all':
            for k in ('blocked', 'held_not_shown', 'skills_line_only', 'true_gaps'): print(f"  {k}: {', '.join(r[k]) or 'none'}")
        if write:
            old = j.get('resume_match') if isinstance(j.get('resume_match'), dict) else {}
            r.update(before=old.get('resume_match'), checked=__import__('datetime').date.today().isoformat(), method='posting lines; see scripts/resume_match.py'); j['resume_match'] = r
            if lvl != 'posting lines': rv.update(rows=rows, level=lvl); j['review'] = rv
    if write: json.dump(J, open(a[0], 'w'), ensure_ascii=False)
    print(f"{n} job(s) scored" + (", saved" if write else ""))
    return 0
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
