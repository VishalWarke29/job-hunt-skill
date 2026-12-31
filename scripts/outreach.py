#!/usr/bin/env python3
"""Personal email outreach: sort every contact, pick a small batch, check the written emails, record what happened. It never sends by itself.

  outreach.py analyse <hub> [<hub> ...]                 sort all contacts into groups and print the counts (writes data/outreach_groups.json in the first hub)
  outreach.py next    <hub> [<hub> ...] [--n 5] [--group role|general]   add the next people to data/outreach_queue.json as "to write"
  outreach.py check   <hub>                              check every written email in the queue; exit 1 when something must change
  outreach.py mark    <hub> <email> approved|sent|bounced|replied|stop|before|drop|hold [YYYY-MM-DD]
  outreach.py due     <hub>                              the approved emails that may leave now: send day, start date, room and bounces are checked
  outreach.py rows    <hub>                              the queue as rows for the sent-emails Google Sheet (JSON, header first)
  outreach.py plan    <hub> [--new]                              give every email in the queue, written ones first, a send date: the daily number, the send days, at most 2 people per company in 7 days
  outreach.py status  <hub>                              today's room, waiting, follow-ups due, stop signals

<hub> is a hub folder with config/user.json, data/jobs.json, data/email_list.json and data/outreach.json. The queue lives in the first hub.
Groups: role = the company has a shown open role with a ready kit (tailored resume). general = no open role on the hub (general resume, one true
reason per person). left out = shared inboxes, personal and university addresses, contacted before, bounced, asked to stop, a skipped country, or the company is full.
Settings (config/user.json "outreach"): {"approval": "ask" (each email needs a yes) or "auto" (the user said in chat that written emails may leave without a yes: they leave on a later day than they were written, so the user can stop them),  or "self" (the user presses send himself: nothing is ever sent for him), "needs_sponsorship": true (skip postings that say no sponsorship), "start_per_day": 5, "max_per_day": 15, "per_company": 4, "at_once_per_company": 2, "send_days": "1-4" (1 = Monday), "send_time": "10:00", "send_slots": ["09:50", "10:00", "10:10"] (optional: the day's number is shared over these times), "send_tz": "America/Los_Angeles", "send_from": "YYYY-MM-DD", "visa_line": {"US": "..."}, "never_email": [], "earlier_mail": "skip" or "ok", "skip_countries": ["Germany"], "big_company": 25 (a company with more people than this on the mailing list: only the people on the job card are used for a role), "tabs": {"UK": "United Kingdom|London", "Europe": "."} (optional: sheet tab by job location, first match wins), "optout": "..."}
"""
import collections, datetime, difflib, hashlib, json, os, re, sys
J = lambda p, d=None: json.load(open(p, encoding='utf-8')) if os.path.exists(p) else d
def W(p, o): json.dump(o, open(p, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
today = lambda: datetime.date.today().isoformat()
norm = lambda x: re.sub(r'\s+', ' ', re.sub(r'\b(inc|llc|ltd|corp|co|gmbh|labs|lab|technologies|technology|the|ai)\b', ' ', re.sub(r'[^a-z0-9 ]+', ' ', str(x or '').lower().replace('&', ' and ')))).strip() or str(x or '').lower().strip()
SHARED = re.compile(r'^(info|hello|hi|team|campus\w*|university\w*|recruiter\w*|jobs?|careers?|hr|contact|support|sales|admin|recruit(ing|ment)?|talent|press|office|people|founders?|hiring|help|privacy|legal|security|noreply|no-reply)@', re.I)
PERSONAL = re.compile(r'@(gmail|yahoo|hotmail|outlook|icloud|aol|proton(mail)?|live|me|msn|qq|rediffmail)\.', re.I); UNI = re.compile(r'\.edu(\.[a-z]{2})?$|\.ac\.[a-z]{2}$|@[\w.-]*univ', re.I)
BOSS = re.compile(r'found|cto|ceo|chief|head|director|vp|vice|manager|lead|principal', re.I)
DEF = {'approval': 'ask', 'needs_sponsorship': False, 'start_per_day': 5, 'max_per_day': 15, 'per_company': 4, 'at_once_per_company': 2, 'big_company': 25, 'tabs': {}, 'never_email': [], 'earlier_mail': 'skip', 'visa_line': {}, 'send_days': '1-7', 'send_from': '', 'send_slots': [], 'skip_countries': ['Germany', 'Berlin', 'Munich', 'München', 'Hamburg', 'Cologne', 'Köln', 'Frankfurt', 'Stuttgart', 'Düsseldorf', 'Leipzig'], 'optout': "If you'd rather not hear from me, just say so and I won't write again."}
def load(hubs):
    H = []
    for h in hubs:
        u = J(h + '/config/user.json', {}); H.append({'dir': h, 'user': u, 'country': u.get('country', ''), 'jobs': J(h + '/data/jobs.json', {'jobs': []})['jobs'], 'list': J(h + '/data/email_list.json', {}).get('contacts') or [], 'out': J(h + '/data/outreach.json', {})})
        if not isinstance(H[-1]['list'], list): H[-1]['list'] = []
    c = dict(DEF); c.update(H[0]['user'].get('outreach') or {}); return H, c, J(hubs[0] + '/data/outreach_queue.json', {'updated': '', 'emails': []})
def skipped(j, c):
    """Only in a country on the skip list: a job that is also in London or New York stays."""
    l = str(j.get('location', '')); return any(x.lower() in l.lower() for x in c['skip_countries']) and not re.search(r'London|New York|San Francisco|United States|\bUSA?\b|\bUK\b|Paris|Amsterdam', l)
def shown(j, u): return j.get('status') in ('Kit ready', 'Applied') and not j.get('hidden') and j.get('resume_file') and ((j.get('resume_match') or {}).get('resume_match') or 0) >= (u.get('min_match') or 0)
def sort_all(H, c, Q):
    sent = {}; before = set(); block = {x.lower() for x in c['never_email']}
    for h in H:
        sent.update(h['out'].get('sent') or {}); block |= {x.lower() for x in (h['out'].get('bounced') or []) + (h['out'].get('skip') or [])}; before |= {x.lower() for x in h['out'].get('contacted_before') or []}
    inq = {e['to'].lower(): e for e in Q['emails']}; per = collections.Counter(norm(e['company']) for e in Q['emails'] if e['state'] not in ('dropped',)); roles = {}
    for h in H:
        for j in h['jobs']:
            if shown(j, h['user']) and not skipped(j, c): roles.setdefault(norm(j['company']), []).append((h, j))
    for k in roles: roles[k].sort(key=lambda x: (x[1]['status'] != 'Applied', -(x[1].get('resume_match') or {}).get('resume_match', 0)))
    P = {}
    def add(to, name, title, company, h, j, src):
        to = (to or '').strip().lower()
        if '@' not in to: return
        o = P.get(to)
        if o and (o['title'] or not title): return
        P[to] = {'to': to, 'name': name or '', 'title': title or '', 'company': company, 'hub': h['country'], 'job': j, 'source': src}
    for h in H:
        for j in h['jobs']:
            if not shown(j, h['user']): continue
            for p in j.get('people') or []:
                if p.get('email') and p.get('email_status', 'verified') == 'verified': add(p['email'], p['name'], p.get('title'), j['company'], h, j, 'role card')
    for h in H:
        for x in h['list']:
            n, co, e = x[0], x[1], x[2]; flag = x[4] if len(x) > 4 else ''; r = roles.get(norm(co)); add(e, n, '', co, h, r[0][1] if r else None, 'list' + (' (' + flag + ')' if flag else ''))
    big = collections.Counter(norm(p['company']) for p in P.values() if p['source'].startswith('list'))
    for p in P.values():
        e = p['to']; why = ''
        if e in block: why = 'stopped, bounced or already in touch'
        elif e in before and c['earlier_mail'] != 'ok': why = 'emailed before this system'
        elif e in sent or (e in inq and inq[e]['state'] != 'dropped'): why = 'already sent or in the queue'
        elif UNI.search(e): why = 'university address'
        elif PERSONAL.search(e): why = 'personal address'
        elif SHARED.match(e): why = 'shared inbox'
        elif not p['name'].strip() or norm(p['name']) and norm(p['company']).startswith(norm(p['name'])): why = 'no person name'
        elif skipped(p['job'] or {}, c): why = 'country on the skip list'
        elif p['job'] and p['source'].startswith('list') and big[norm(p['company'])] > c['big_company']: why = 'big company, only on the mailing list: use the people on the job card'
        elif per[norm(p['company'])] >= c['per_company']: why = 'company already has %d' % c['per_company']
        p['why'] = why; p['group'] = 'left out' if why else 'role' if p['job'] else 'general'
    return P, per
def analyse(H, c, Q):
    P, _ = sort_all(H, c, Q); g = collections.Counter(p['group'] for p in P.values()); L = collections.Counter(p['why'] for p in P.values() if p['why'])
    co = {k: collections.Counter(norm(p['company']) for p in P.values() if p['group'] == k) for k in ('role', 'general')}
    r = {'updated': today(), 'people': len(P), 'role': {'people': g['role'], 'companies': len(co['role']), 'within_limit': sum(min(v, c['per_company']) for v in co['role'].values()), 'with_title': sum(1 for p in P.values() if p['group'] == 'role' and p['title'])},
         'general': {'people': g['general'], 'companies': len(co['general']), 'within_limit': sum(min(v, c['per_company']) for v in co['general'].values())}, 'left_out': dict(L.most_common()),
         'biggest_general': [[k, v] for k, v in co['general'].most_common(8)]}
    W(H[0]['dir'] + '/data/outreach_groups.json', r); print(json.dumps(r, indent=1)); return r
def closed(c):
    a, _, b = str(c['send_days']).partition('-'); d = datetime.date.today()
    if c['send_from'] and today() < c['send_from']: return 'sending starts on ' + c['send_from']
    if not int(a) <= d.isoweekday() <= int(b or a): return 'no sending on a ' + d.strftime('%A')
    return ''
def bounces(Q):
    d = (datetime.date.today() - datetime.timedelta(days=7)).isoformat(); return len([e for e in Q['emails'] if e['state'] == 'bounced' and e.get('bounced_on', '') >= d])
def ready(e, c):
    """May this email leave? A yes from the user, or approval 'auto' and written on an earlier day."""
    if not e.get('draft_id') or e.get('send_on', '') > today(): return False
    if c['approval'] == 'self': return False
    if e['state'] == 'approved': return bool(e.get('approved_on'))
    return c['approval'] == 'auto' and e['state'] == 'written' and bool(e.get('drafted')) and e['drafted'] < today()
def due(H, c, Q):
    bad = {} if closed(c) else problems(H, c, Q)
    why = ('the user sends these himself' if c['approval'] == 'self' else '') or closed(c) or ('two or more bounces in 7 days' if bounces(Q) >= 2 else ''); r, cap = room(H, c, Q); L = [] if why else [e for e in Q['emails'] if ready(e, c) and e['to'] not in bad][:r]
    S = c['send_slots'] or [c.get('send_time', '')]; q, m = divmod(len(L), len(S)); at = [s for i, s in enumerate(S) for _ in range(q + (i < m))]   # the day's number, shared over the slots
    for e, s in zip(L, at): print(json.dumps(dict({'slot': s}, **{k: e.get(k, '') for k in ('to', 'subject', 'draft_id', 'resume')}), ensure_ascii=False))
    for k in bad: print('held back, fix first:', k, '|', '; '.join(bad[k]))
    print('%d to send now (%d a day this week)%s' % (len(L), cap, ': ' + why if why else ''))
def room(H, c, Q):
    s = collections.Counter(d for h in H for d in (h['out'].get('sent') or {}).values()); days = sorted(s); first = days[0] if days else None
    wk = (datetime.date.today() - datetime.date.fromisoformat(first[:10])).days // 7 if first else 0
    cap = min(c['max_per_day'], c['start_per_day'] * (wk + 1))
    if closed(c): return 0, cap
    return max(0, cap - s[today()]), cap
def plan(H, c, Q, new=False):
    D = datetime.date; a, _, b = str(c['send_days']).partition('-'); first = min([d for h in H for d in (h['out'].get('sent') or {}).values()] + [c['send_from'] or today()]); start = D.fromisoformat(first[:10])
    n = collections.Counter(d[:10] for h in H for d in (h['out'].get('sent') or {}).values()); co = collections.defaultdict(list)
    for e in Q['emails']:
        if e['state'] == 'sent' and e.get('sent_on'): co[norm(e['company'])].append(D.fromisoformat(e['sent_on'][:10]))
    L = sorted([e for e in Q['emails'] if e['state'] in ('written', 'approved', 'to write')], key=lambda e: (e['group'] != 'role', e['state'] == 'to write')); d0 = max(D.today(), start)
    if new:   # keep every date already given (the sheet may be in use), fill in only the people without one
        for e in L:
            if e.get('send_on'): n[e['send_on']] += 1; co[norm(e['company'])].append(D.fromisoformat(e['send_on']))
        L = [e for e in L if not e.get('send_on')]
    for e in L:
        d = d0; k = norm(e['company'])
        while True:
            cap = min(c['max_per_day'], c['start_per_day'] * (max(0, (d - start).days) // 7 + 1))
            if int(a) <= d.isoweekday() <= int(b or a) and n[d.isoformat()] < cap and d not in co[k] and sum(abs((d - x).days) < 7 for x in co[k]) < 2: break
            d += datetime.timedelta(days=1)
        e['send_on'] = d.isoformat(); n[e['send_on']] += 1; co[k].append(d)
    W(H[0]['dir'] + '/data/outreach_queue.json', Q); print('%d emails planned' % len(L)); [print(' ', x, y) for x, y in sorted(collections.Counter(e['send_on'] for e in L).items())]
def nxt(H, c, Q, n, group):
    P, per = sort_all(H, c, Q); wait = collections.Counter(norm(e['company']) for e in Q['emails'] if e['state'] in ('to write', 'written', 'approved', 'sent'))
    L = [p for p in P.values() if p['group'] == group]
    if group == 'role': L.sort(key=lambda p: (not p['title'], p['hub'] != H[0]['country'], p['job']['status'] != 'Applied', -(p['job'].get('resume_match') or {}).get('resume_match', 0), not BOSS.search(p['title'])))
    else:
        size = collections.Counter(norm(p['company']) for p in L); L.sort(key=lambda p: (size[norm(p['company'])], hashlib.md5(p['to'].encode()).hexdigest()))   # small companies first: a real person reads it
    out = []; new = set()
    for p in L:
        k = norm(p['company'])
        if len(out) >= n: break
        if c['approval'] != 'self' and (k in new or wait[k] >= c['at_once_per_company']): continue   # drafts the user sends himself: everybody, the plan spreads the dates
        j = p['job']
        if j:
            h = next((h for h in H if any(x is j for x in h['jobs'])), H[0]); t = h.setdefault('jds', J(h['dir'] + '/data/jds.json', {})).get(j['id'], '')
            if NOAI.search(str(t)): print('skipped, the posting asks people not to write with AI, the user writes this one:', p['company'], p['to']); continue
            if NOCONTACT.search(str(t)): print('skipped, the posting asks people not to contact the team:', p['company'], p['to']); continue
            if c['needs_sponsorship'] and NOSPON.search(str(t) + ' ' + str(j.get('gaps', ''))): print('skipped, the posting says no sponsorship:', p['company'], p['to']); continue
        new.add(k)
        out.append({'to': p['to'], 'name': p['name'], 'title': p['title'], 'company': p['company'], 'hub': p['hub'], 'group': group, 'job_id': j['id'] if j else '', 'role': j['role'] if j else '', 'resume': os.path.basename(j['resume_file']) if j else 'general resume',
                    'reason': '', 'reason_source': '', 'subject': '', 'body': '', 'state': 'to write', 'added': today()})
        if c['tabs']: out[-1]['tab'] = next((k for k, x in c['tabs'].items() if re.search(x, str((j or {}).get('location', '')), re.I)), '')
    Q['emails'] += out; Q['updated'] = today(); W(H[0]['dir'] + '/data/outreach_queue.json', Q)
    for e in out: print('%-34s %-22s %-26s %s' % (e['to'], e['name'], e['title'][:26], (e['company'] + ': ' + e['role'])[:60]))
    print('%d added. Room today: %d of %d.' % (len(out), *room(H, c, Q)))
NOSPON = re.compile(r"(unable to|cannot|can't|do not|don't|not able to|won't|will not)( \w+){0,2} sponsor|sponsorship (is |are )?not (available|offered|provided|possible)|no visa sponsorship(?! (line|section))", re.I)
NOAI = re.compile(r"(don't|do not|please avoid|without) (use |using )?(ai|chatgpt|llms?)\b.{0,40}(write|message|application|email|cover)|no ai[- ](written|generated)", re.I)
NOCONTACT = re.compile(r"(do not|don't|please do not|please don't) (contact|email|message|reach out to) (any|our|the|us)\b.{0,80}", re.I)
LINK = re.compile(r'https?://|www\.|\b[a-z0-9-]+\.(com|io|ai|dev|org|net|me|co)/', re.I)
BAD = re.compile(r'\b(former(ly)?|ex-|laid off|let go|unemployed|my (job|contract|role|work) ended|desperate|i hope this (email|message) finds you|to whom it may concern|passionate|leverage[ds]?|synergy|delve)\b|[—]|\[[^\]]+\]|\{|dear sir', re.I)
GAP = re.compile(r"(\b(i|i've|we) (haven't|have not|hadn't|never|don't have|do not have|lack|have less|have little)\b|\bi've (never|only|done less|used \S+ (far )?less)|\b(is|are|was|be|a) (still )?new (to me|for me|domain|area)|\bi'd be new\b|\b(still have|still need|would have|need) to learn\b|\bless than the\b|\bi'm not (an? )?(expert|sure)|\bnot (yet|on azure|in production)\b|\bunfortunately\b|\balthough i\b|\beven though i\b)", re.I)
STIFF = re.compile(r"(caught my (attention|eye)|stood out to me|i like that your|is what draws me|draws me to|interests me because|i was impressed|i came across|express (my )?interest|aligns? with|excited (about|by|to)|would you consider me|any other suitable)", re.I)
def unsign(t, H): return re.split(r'\n\n(?:[A-Z][\w ]{1,20},\n)?' + re.escape(H[0]['user'].get('name') or '\0'), t)[0]   # the text without "Thanks," and the signature
def problems(H, c, Q):
    L = [e for e in Q['emails'] if e['state'] in ('written', 'approved')]; bad = {}; old = [e for e in Q['emails'] if e.get('body')]
    seen = {}
    def near(e):   # the user's own words, and the groups of three words in them
        if id(e) not in seen:
            t = re.sub(r'\s+', ' ', unsign(e['body'], H).replace(c['optout'], '').replace((c['visa_line'] or {}).get(e.get('hub'), '') or '\0', '')); v = t.lower().split(); seen[id(e)] = t, set(zip(v, v[1:], v[2:]))
        return seen[id(e)]
    for e in L:
        w = lambda m: bad.setdefault(e['to'], []).append(m); b = e['body']; n = len(re.findall(r"\S+", unsign(b, H))); f = e['name'].split(' ')[0]
        if not b.startswith(('Hi %s,' % f, 'Hello %s,' % f)): w('must start with "Hi %s,"' % f)
        note = e.get('style') == 'note'   # the short style (references/voice.md, "Reach-out emails"); older emails keep the older limits until they are rewritten
        lo, hi = (80, 270) if e['group'] == 'general' else (45, 200)
        if note:
            lo, hi = c.get('words') or (35, 125); vl = (c['visa_line'] or {}).get(e.get('hub'), ''); n = len(re.findall(r'\S+', unsign(b, H).replace(vl or '\0', '').replace(c['optout'], '')))
            if len(e['subject'].split()) > 8: w('subject over 8 words')
            if re.search(r'\d{2,}', e['subject']): w('a number in the subject: put it in the text')
            if not 1 <= b.count('?') <= 2: w('%d questions: ask one small question' % b.count('?'))
            own = unsign(b, H).replace(vl or '\0', '').replace(c['optout'], '')
            for x in c.get('avoid') or []: w('must not say "%s"' % x) if x.lower() in b.lower() else None
            for x in c.get('must') or []: w('must say "%s"' % x) if x.lower() not in b.lower() else None
            m = GAP.search(own.replace('\u2019', "'")); w('says what the user lacks: "%s". Leave it out, never claim the skill either' % m[0]) if m else None
            k = re.findall(r'\d[\d.,]*', own.replace(e.get('role') or '\0', '').replace(e['company'], '')); w('%d numbers: keep at most one and say in words what changed for people' % len(k)) if len(k) > 1 else None
            m = STIFF.search(b); w('wording: "%s": say why you write in plain words' % m[0]) if m else None
            if len([x for x in e.get('employers', []) if x.lower() in b.lower()]) > 2: w('a tour of jobs: keep one main proof')
        if not lo <= n <= hi: w('%d words (%d to %d)' % (n, lo, hi))
        if e['group'] == 'general' and re.search(r"\b(don't|do not|didn't|couldn't|no) (see |find |have )?(an? |any )?(open|matching|suitable) (role|job|position)", b, re.I): w('says there is no open role: ask whether they have one instead')
        if not e['subject'] or len(e['subject']) > 70: w('subject missing or over 70 characters')
        if re.match(r'(re|fwd?):', e['subject'], re.I): w('subject pretends to be a reply')
        if e['company'].split(' ')[0].lower() not in (b + e['subject']).lower(): w('does not name the company')
        if not e.get('gmail_checked'): w('Gmail was not searched for earlier mail to this address (gmail_checked)')
        if not e.get('reason') or not e.get('reason_source'): w('no true reason with its source')
        if e['group'] == 'role' and e['role'].split(',')[0].split(' (')[0].lower()[:14] not in (b + e['subject']).lower(): w('does not name the role')
        if c['optout'] not in b: w('the opt-out line is missing')
        m = BAD.search(b + ' ' + e['subject']);  w('wording: "%s"' % m[0]) if m else None
        if H[0]['user'].get('name', '') not in b: w('not signed')
        visa = (c['visa_line'] or {}).get(e.get('hub'), '')
        if visa and visa not in b: w('the visa line for %s is missing' % e.get('hub'))
        if re.search(r'^\s*([-*•]|\d+[.)])\s', b, re.M): w('bullet points or a list: write plain paragraphs')
        me = (next((h['out'].get('from') for h in H if h['country'] == e.get('hub')), '') or H[0]['out'].get('from') or '').lower(); other = [x for x in re.findall(r'[\w.+-]+@[\w-]+(?:\.[\w-]+)+', b.lower()) if me and x != me]
        if other: w('shows %s, but the mail leaves from %s' % (other[0], me))
        if LINK.search(re.sub(r'\S+@\S+', '', b)): w('web address in the text: the Gmail connector turns it into a long redirect that can expire. Leave it out, the links are on the resume')
        if re.search(r'\b(today|yesterday|this week|last week|tomorrow)\b', b, re.I): w('"%s" can be wrong by the day it is sent' % re.search(r'\b(today|yesterday|this week|last week|tomorrow)\b', b, re.I)[0])
        k, g = near(e)
        for o in old:
            if o is e: continue
            k2, g2 = near(o)
            if len(g & g2) < .3 * min(len(g), len(g2)): continue   # a quick look first: letter by letter is slow with hundreds of emails
            r = difflib.SequenceMatcher(None, k, k2).ratio()
            if r > .6: w('%.0f%% the same as the one to %s: write it for this person' % (r * 100, o['to']))
    return bad
def check(H, c, Q):
    bad = problems(H, c, Q); print('%d written, %d to fix' % (len([e for e in Q['emails'] if e['state'] in ('written', 'approved')]), sum(map(len, bad.values())))); [print('  %s: %s' % (k, x)) for k in bad for x in bad[k]]; return bool(bad)
ROWS = ['Status', 'Send date', 'Sent on', 'Name', 'Title', 'Company', 'Email', 'Type', 'Role', 'Subject', 'Email text', 'Resume', 'Job description', 'Job description file', 'Job link', 'Sent from', 'Reply or note']
def rows(H, c, Q):
    """Tab name -> rows (header first), one row per email, in ROWS order. Status: Draft coming, Drafted (older style, waits for its rewrite), Ready to send, Scheduled, Sent, Replied, Bounced, Stopped."""
    jd = J(H[0]['dir'] + '/data/jds.json', {}); jobs = {j['id']: j for h in H for j in h['jobs']}; N = {'to write': 'Draft coming', 'written': 'Scheduled' if c['approval'] == 'auto' else 'Ready to send' if c['approval'] == 'self' else 'Waiting for a yes', 'approved': 'Scheduled', 'held': 'Stopped', 'stopped': 'Stopped'}
    out = {}
    for e in Q['emails']:
        if e['state'] == 'dropped' or not e.get('body') and e['state'] != 'to write': continue
        j = jobs.get(e.get('job_id') or '', {}); t = jd.get(e.get('job_id') or '') or ''; t = t if isinstance(t, str) else json.dumps(t, ensure_ascii=False)
        t = '\n'.join(l for l in t.split('\n') if not re.match(r'[-* ]*(date )?(captured|text type)', l, re.I)); out.setdefault(e.get('tab') or H[0]['country'], [ROWS]).append(['Drafted' if c['approval'] == 'self' and e['state'] == 'written' and e.get('style') != 'note' else N.get(e['state'], e['state'].capitalize()), e.get('send_on', ''), e.get('sent_on', ''), e['name'], re.sub(r'\s*\(.*', '', e['title']), e['company'], e['to'], 'Role-specific' if e['group'] == 'role' else 'General', e.get('role', ''), e['subject'], e['body'], e.get('resume_link') or e['resume'], t[:6000], e.get('jd_link', ''), j.get('url') or e.get('posting', ''), H[0]['out'].get('from', ''), e.get('note', '')])
    print(json.dumps(out, ensure_ascii=False))
def mark(H, c, Q, to, st, day):
    to = to.lower(); e = next((x for x in Q['emails'] if x['to'] == to), None); O = H[0]['out']; p = H[0]['dir'] + '/data/outreach.json'
    if st == 'sent':
        if e and e['state'] != 'approved' and not (c['approval'] in ('auto', 'self') and e['state'] == 'written'): sys.exit('STOP: %s is "%s", not approved. Only an approved email can be marked sent.' % (to, e['state']))
        O.setdefault('sent', {})[to] = day; O['log'] = [{'date': d, 'sent': n} for d, n in sorted(collections.Counter(O['sent'].values()).items())]
    if st == 'bounced' and to not in O.setdefault('bounced', []): O['bounced'].append(to)
    if st == 'stop' and to not in O.setdefault('skip', []): O['skip'].append(to)
    if st == 'before' and to not in O.setdefault('contacted_before', []): O['contacted_before'].append(to)
    if e: e['state'] = {'hold': 'held', 'stop': 'stopped', 'before': 'dropped', 'drop': 'dropped'}.get(st, st); e[st + '_on'] = day
    O['updated'] = today(); W(p, O); W(H[0]['dir'] + '/data/outreach_queue.json', Q); print(to, st)
def status(H, c, Q):
    s = collections.Counter(e['state'] for e in Q['emails']); r = room(H, c, Q); print('room today %d of %d | %s' % (*r, dict(s)))
    d = (datetime.date.today() - datetime.timedelta(days=7)).isoformat(); f = [e['to'] for e in Q['emails'] if e['state'] == 'sent' and not e.get('followed_up') and e.get('sent_on', '9') <= d]; print('one follow-up possible (7+ days, no reply):', ', '.join(f) or 'none')
    b = [e for e in Q['emails'] if e['state'] == 'bounced' and e.get('bounced_on', '') >= d]
    if len(b) >= 2: print('STOP SENDING: %d bounces in 7 days. Check the addresses before any more.' % len(b))
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 2: sys.exit(__doc__)
    cmd = a.pop(0); n, g = 5, 'role'
    if '--n' in a: i = a.index('--n'); n = int(a[i + 1]); del a[i:i + 2]
    if '--group' in a: i = a.index('--group'); g = a[i + 1]; del a[i:i + 2]
    keep = '--new' in a; a = [x for x in a if x != '--new']
    if cmd == 'mark': H, c, Q = load(a[:1]); mark(H, c, Q, a[1], a[2], a[3] if len(a) > 3 else today())
    else:
        H, c, Q = load(a)
        if cmd == 'analyse': analyse(H, c, Q)
        elif cmd == 'next': nxt(H, c, Q, min(n, c['max_per_day']), g)
        elif cmd == 'check': sys.exit(check(H, c, Q))
        elif cmd == 'due': due(H, c, Q)
        elif cmd == 'plan': plan(H, c, Q, keep)
        elif cmd == 'rows': rows(H, c, Q)
        elif cmd == 'status': status(H, c, Q)
        else: sys.exit(__doc__)
