#!/usr/bin/env python3
"""Read the live job lists of the companies in config/user.json (Ashby, Greenhouse, Lever, SmartRecruiters).

  company_feeds.py run <folder> "<country>" [--show 15]   read every list, print new roles that may fit, save the texts
  company_feeds.py judge <folder> <key> "<reason>"        a printed role was looked at and does not fit: do not show it again
  company_feeds.py plan <folder> "<country>" [--n 25]     companies without such a list: which to open by hand in this run
  company_feeds.py discover <folder> "<country>"          look for the official list of companies that have none saved
  company_feeds.py open <folder> "<country>"              saved jobs on these lists: still there or gone

Reads config/user.json (company_boards, company_boards_hourly, company_sites) and data/jobs.json. State is kept in
data/jobs.json under "feeds". Texts of the printed roles go to feeds_out.json in the folder (never publish that file).
A list that cannot be read is named, and proves nothing about its jobs.
"""
import sys, os, re, json, html, datetime, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

UA = {'User-Agent': 'job-search/1.0', 'Accept': 'application/json'}
norm = lambda s: re.sub(r'[^a-z0-9]', '', re.sub(r'\(.*?\)', '', (s or '').lower()))
ROLE = re.compile(r'machine learning|\bml\b|\bai\b|\bllm|\bnlp\b|applied scien|data (engineer|scien|analy)|analytics engineer|(product|growth|business intelligence|bi) analyst|forward deployed|founding.{0,30}(engineer|develop|scien)|software (engineer|develop)|full.?stack|back.?end|front.?end|member of technical staff|research engineer|(product|platform|deployment|solutions|python|gpu|inference) engineer|engineer.*(new grad|early career|university)|new grad.*(engineer|analyst|scientist)|developer technology', re.I)
OUT = re.compile(r'\b(senior|sr|snr|staff|principal|lead|leader|manager|director|head|vp|vice president|president|chief|cto|architect|intern|internship|werkstudent|working student|phd|distinguished|expert|sales|account|recruit\w*|marketing|counsel|designer|qa|sdet|mechanical|electrical|hardware|firmware|embedded|manufacturing|ios|android|iii|iv|l[4-9]|product management|advocate|specialist|consultant|(customer|member) experience|support engineer|security engineer|kotlin|ruby|ror|golang|c#|php|salesforce)\b|\.net\b|co-?founder|sr\.', re.I)
US_STATE = r'\b(AL|AK|AZ|AR|CA|CO|CT|DE|FL|GA|HI|ID|IL|IA|KS|KY|LA|ME|MD|MA|MI|MN|MS|MO|MT|NE|NV|NH|NJ|NM|NY|NC|ND|OH|OK|OR|PA|RI|SC|SD|TN|TX|UT|VT|VA|WA|WV|WI|DC)\b'
US = re.compile(r'(?i:united states|san francisco|bay area|new york|seattle|los angeles|boston|austin|chicago|denver|palo alto|mountain view|sunnyvale|san jose|menlo park|redwood city|san mateo|atlanta|miami|washington|california|texas|philadelphia|north america|brooklyn|salt lake|san diego|portland|\bnyc\b)|\bU\.?S\.?A?\b|\bSF\b|' + US_STATE)
IN = re.compile(r'(?i:\bindia\b|bengaluru|bangalore|hyderabad|pune\b|mumbai|gurgaon|gurugram|noida|chennai|delhi|kolkata|ahmedabad|karnataka|maharashtra|telangana|tamil nadu|kochi|jaipur|indore)|\bIN\b')
EU = re.compile(r'united kingdom|\bUK\b|\bGB\b|england|scotland|london|manchester|cambridge, (uk|eng)|edinburgh|ireland|dublin|germany|berlin|munich|münchen|hamburg|cologne|france|paris|netherlands|amsterdam|spain|madrid|barcelona|portugal|lisbon|italy|milan|poland|warsaw|krak|sweden|stockholm|denmark|copenhagen|norway|oslo|finland|helsinki|switzerland|zurich|zürich|geneva|austria|vienna|belgium|brussels|czech|prague|romania|bucharest|hungary|budapest|estonia|tallinn|lithuania|vilnius|latvia|greece|athens|bulgaria|sofia|croatia|serbia|luxembourg|cyprus|malta|\bEU\b|\bEMEA\b|europe', re.I)
PLACE = {'US': US, 'India': IN, 'Europe and UK': EU}
def fits_place(country, place):
    p = place or ''
    if country in PLACE:
        if country == 'India' and re.search(r'indiana|united states', p, re.I) and not re.search(r'\bindia\b', p, re.I): return False
        if PLACE[country].search(p): return True
        if any(r.search(p) for c, r in PLACE.items() if c != country): return False
        return country == 'US' and bool(re.search(r'remote', p, re.I)) and len(p) < 25
    return country.lower() in p.lower()

def get(url):
    for i in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=25) as r: return json.loads(r.read().decode('utf-8', 'replace'))
        except urllib.error.HTTPError as e:
            if e.code in (404, 410): return 404
            if e.code == 429 and i == 0:
                import time; time.sleep(8); continue
            return 'HTTP %d' % e.code
        except Exception as e:
            if i: return type(e).__name__
text = lambda h: re.sub(r'\n\s*\n+', '\n', re.sub(r'<[^>]+>', ' ', re.sub(r'</(p|li|h\d|div|ul)>|<br ?/?>', '\n', html.unescape(html.unescape(h or ''))))).strip()

def feed_of(link):
    for kind, rx in (('ashby', r'jobs\.ashbyhq\.com/([^/?#]+)'), ('greenhouse', r'(?:job-boards|boards)(?:\.eu)?\.greenhouse\.io/([^/?#]+)'),
                     ('lever', r'jobs\.lever\.co/([^/?#]+)'), ('lever_eu', r'jobs\.eu\.lever\.co/([^/?#]+)'), ('smart', r'(?:jobs|careers)\.smartrecruiters\.com/([^/?#]+)')):
        m = re.search(rx, link or '', re.I)
        if m and m.group(1).lower() not in ('embed', 'j', 'jobs'): return kind, m.group(1)

def read(kind, slug, full=True):
    """-> list of {id,title,place,date,url,text} or a string that says why not"""
    if kind == 'ashby':
        d = get('https://api.ashbyhq.com/posting-api/job-board/' + slug)
        if not isinstance(d, dict): return 'no such list' if d == 404 else str(d)
        o = []
        for j in d.get('jobs', []):
            if j.get('isListed') is False: continue
            pl = [j.get('location') or ''] + [x.get('location', '') for x in j.get('secondaryLocations') or []]
            c = ((j.get('address') or {}).get('postalAddress') or {}).get('addressCountry')
            o.append(dict(id=j['id'], title=j['title'], place='; '.join(x for x in pl + [c or '', 'Remote' if j.get('isRemote') else ''] if x), date=(j.get('publishedAt') or '')[:10], url=j['jobUrl'], text=j.get('descriptionPlain') or text(j.get('descriptionHtml'))))
        return o
    if kind == 'greenhouse':
        d = get('https://boards-api.greenhouse.io/v1/boards/%s/jobs%s' % (slug, '?content=true' if full else ''))
        if not isinstance(d, dict): return 'no such list' if d == 404 else str(d)
        return [dict(id=str(j['id']), title=j['title'], place='; '.join(x for x in [(j.get('location') or {}).get('name') or ''] + [y.get('location') or '' for y in j.get('offices') or []] if x), date=(j.get('first_published') or j.get('updated_at') or '')[:10], url=j['absolute_url'], text=text(j.get('content')), deadline=(j.get('application_deadline') or '')[:10]) for j in d.get('jobs', [])]
    if kind.startswith('lever'):
        d = get('https://api%s.lever.co/v0/postings/%s?mode=json' % ('.eu' if kind == 'lever_eu' else '', slug))
        if not isinstance(d, list): return 'no such list' if d == 404 else str(d)
        o = []
        for j in d:
            c = j.get('categories') or {}
            o.append(dict(id=j['id'], title=j['text'], place='; '.join(c.get('allLocations') or [c.get('location') or '']) + '; ' + (j.get('country') or '') + ('; Remote' if j.get('workplaceType') == 'remote' else ''), date=datetime.datetime.fromtimestamp((j.get('createdAt') or 0) / 1000, datetime.timezone.utc).strftime('%Y-%m-%d'), url=j['hostedUrl'],
                          text='\n'.join([j.get('descriptionPlain') or ''] + [x['text'] + '\n' + text(x['content']) for x in j.get('lists') or []] + [j.get('additionalPlain') or ''])))
        return o
    o, off = [], 0
    while True:
        d = get('https://api.smartrecruiters.com/v1/companies/%s/postings?limit=100&offset=%d' % (slug, off))
        if not isinstance(d, dict): return 'no such list' if d == 404 else str(d)
        for j in d.get('content', []):
            l = j.get('location') or {}; c = (l.get('country') or '').upper()
            o.append(dict(id=j['id'], title=j['name'], place='%s, %s, %s' % (l.get('city'), l.get('region'), {'US': 'United States', 'IN': 'India', 'GB': 'United Kingdom'}.get(c, c)) + ('; Remote' if l.get('remote') else ''), cc=c, date=(j.get('releasedDate') or '')[:10], url='https://jobs.smartrecruiters.com/%s/%s' % (slug, j['id']), text='', ref=j.get('ref')))
        off += 100
        if off >= min(d.get('totalFound', 0), 1000): return o or 'empty or no such list'

EUCC = set('AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE NO CH IS GB'.split())
def years(t):
    v = [int(a) for a in re.findall(r'(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|–|to)\s*\d{1,2}\+?\s*)?(?:years|yrs)\b(?![^.\n]{0,25}(?:old|ago|in business|vesting|cliff|company))', t or '', re.I)]
    v = [x for x in v if x < 16]
    return (min(v), max(v)) if v else None
def flags(t):
    o = []
    if re.search(r'(not|unable|cannot|can\'t|won\'t|no)\b[^.\n]{0,60}\bsponsor|without[^.\n]{0,40}sponsor|sponsorship[^.\n]{0,40}(not|unavailable)', t, re.I): o.append('visa line: read it')
    if re.search(r'U\.?S\.? citizen|security clearance|\bITAR\b|green card', t, re.I): o.append('citizen or clearance words: read them')
    return o

def load(d): return json.load(open(d + '/config/user.json')), json.load(open(d + '/data/jobs.json'))
def save(d, J):
    json.dump(J, open(d + '/data/jobs.json', 'w'), ensure_ascii=False)
def lists(U, J, country, every=False):
    """company -> (kind, slug), from the saved links and from the links of the saved jobs"""
    CB = U.get('company_boards', {}); o = {}
    # the lists of the other countries too: a company listed under one country often has jobs in this one
    for n, l in CB.get(country, []) + ([x for c, b in CB.items() if c != country for x in b] if every else []):
        f = feed_of(l) or feed_of((J.get('feeds', {}).get('found') or {}).get(n))
        if f and f not in o: o[f] = n
    have = {norm(n) for n in o.values()}
    for j in J['jobs']:
        f = feed_of(j.get('url'))
        if f and f not in o and norm(j['company']) not in have: o[f] = j['company']; have.add(norm(j['company']))
    return o

def run(d, country, show=15):
    U, J = load(d); F = J.setdefault('feeds', {}); L = lists(U, J, country, True)
    keys = list(L)
    with ThreadPoolExecutor(8) as ex: R = dict(zip(keys, ex.map(lambda k: read(*k), keys)))
    ids = ' '.join((j.get('url') or '') + ' ' + (j.get('old_url') or '') for j in J['jobs']).lower()
    names = {(norm(j['company']), norm(j['role'])) for j in J['jobs']}
    judged = F.setdefault('judged', {}); bad, cand, total = [], [], 0
    for k, r in R.items():
        if isinstance(r, str): bad.append('%s (%s)' % (L[k], r)); continue
        total += len(r)
        for p in r:
            t = p['title']
            if not ROLE.search(t) or OUT.search(t): continue
            if k[0] == 'smart' and country in PLACE: ok = p['cc'] in {'US': {'US'}, 'India': {'IN'}}.get(country, EUCC)
            else: ok = fits_place(country, p['place'])
            if not ok or p['id'].lower() in ids or p['id'] in judged or (norm(L[k]), norm(t)) in names: continue
            p['company'] = L[k]; cand.append(p)
    keep, old = [], 0
    for p in sorted(cand, key=lambda p: p['date'], reverse=True):
        if p.get('ref') and len(keep) < show * 2:
            x = get(p['ref'])
            if isinstance(x, dict): p['text'] = '\n'.join(s.get('title', '') + '\n' + text(s.get('text')) for s in ((x.get('jobAd') or {}).get('sections') or {}).values() if s.get('text'))
        y = years(p['text']); p['years'] = y
        if y and y[0] >= 4: old += 1; judged[p['id']] = 'asks %d+ years' % y[0]; continue
        p['flags'] = flags(p['text']); keep.append(p)
    # new grad titles first, then the newest; at most 3 per company in one run, so that one company does not fill the list
    keep.sort(key=lambda p: not re.search(r'new grad|university|early career|entry|junior|associate|graduate|\bi\b', p['title'], re.I))
    n, a, b = {}, [], []
    for p in keep: n[p['company']] = n.get(p['company'], 0) + 1; (a if n[p['company']] <= 3 else b).append(p)
    keep = a + b
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    F['last'] = {**(F.get('last') or {}), country: dict(when=now, lists=len(L), read=len(L) - len(bad), jobs=total, waiting=len(keep), not_read=bad)}
    json.dump({p['id']: p for p in keep[:show]}, open(d + '/feeds_out.json', 'w'), ensure_ascii=False, indent=1); save(d, J)
    print('Company lists (%s): %d of %d read live at %s, %d open jobs in all, %d may fit and are not looked at yet; %d left out (4+ years).' % (country, len(L) - len(bad), len(L), now, total, len(keep), old))
    if bad: print('Not read: ' + '; '.join(bad))
    for p in keep[:show]: print('- %s | %s | %s | %s | %s | posted %s | %s%s' % (p['id'], p['company'], p['title'], p['place'][:70], 'years %s' % (p['years'],) if p['years'] else 'no years named', p['date'], p['url'], ' | ' + '; '.join(p['flags']) if p['flags'] else ''))

def judge(d, key, why):
    U, J = load(d); J.setdefault('feeds', {}).setdefault('judged', {})[key] = why[:120]; save(d, J); print('saved')

def plan(d, country, n=25):
    U, J = load(d); F = J.setdefault('feeds', {}); have = {norm(x) for x in lists(U, J, country).values()}
    B = [b for b in U['company_boards'].get(country, []) if norm(b[0]) not in have]; S = U.get('company_sites', {})
    H = {norm(x) for x in (U.get('company_boards_hourly') or {}).get(country, [])}
    first = [b for b in B if norm(b[0]) in H]; rest = [b for b in B if norm(b[0]) not in H]; P = F.setdefault('next', {})
    def take(k, L, m):
        if not L: return []
        i = P.get(country + k, 0) % len(L); o = (L[i:] + L[:i])[:m]; P[country + k] = (i + len(o)) % len(L); return o
    a = take(' first', first, n * 3 // 5); T = a + take(' rest', rest, n - len(a)); save(d, J)
    print('%d companies have no readable list (%d are to be looked at first). In this run:' % (len(B), len(first)))
    for c, l in T: print('- %s | %s' % (c, l or (S.get(c, '') + '  (find the careers page here)' if S.get(c) else 'no website saved: one search')))

def discover(d, country):
    U, J = load(d); F = J.setdefault('feeds', {}); found = F.setdefault('found', {}); have = {norm(x) for x in lists(U, J, country).values()}; S = U.get('company_sites', {})
    todo = [b for b in U['company_boards'].get(country, []) if norm(b[0]) not in have and b[0] not in (F.get('looked') or [])]
    def one(b):
        c, link = b; site = S.get(c) or (link if link and 'ycombinator' not in link else ''); dom = re.sub(r'^https?://(www\.|jobs\.|careers\.|apply\.)*', '', site).split('/')[0].lower()
        base = re.sub(r'\(.*?\)', '', c).strip(); core = dom.rsplit('.', 1)[0]
        for s in dict.fromkeys(x for x in (norm(base), re.sub(r'[^a-z0-9]+', '-', base.lower()).strip('-'), core, dom) if len(x) > 1 and '/' not in x):
            for kind in ('ashby', 'greenhouse', 'lever'):
                r = read(kind, s)
                if not isinstance(r, list) or not r: continue
                body = ' '.join(p['text'] for p in r[:6]).lower()
                # proof that it is this company: its own website is named in the postings or in their links
                if dom and '.' in dom and (re.search(r'(?<![a-z0-9-])' + re.escape(dom), body) or any(dom in p['url'].lower() for p in r[:3])):
                    return c, {'ashby': 'https://jobs.ashbyhq.com/', 'greenhouse': 'https://job-boards.greenhouse.io/', 'lever': 'https://jobs.lever.co/'}[kind] + s, len(r)
        return c, None, 0
    with ThreadPoolExecutor(8) as ex: R = list(ex.map(one, todo))
    for c, l, n in R:
        if l: found[c] = l; print('- %s | %s | %d jobs' % (c, l, n))
    F['looked'] = sorted(set(F.get('looked') or []) | {b[0] for b in todo}); save(d, J)
    print('%d looked at, %d official lists found' % (len(todo), sum(bool(l) for _, l, _ in R)))

def still_open(d, country):
    U, J = load(d); need = {}
    for j in J['jobs']:
        f = feed_of(j.get('url'))
        if f and j.get('status') in ('New', 'Kit ready'): need.setdefault(f, []).append(j)
    with ThreadPoolExecutor(8) as ex: R = dict(zip(need, ex.map(lambda k: read(k[0], k[1], False), need)))
    today = datetime.date.today().isoformat(); n = 0
    for f, js in need.items():
        if isinstance(R[f], str): print('list not readable, not proof: %s: %s' % (js[0]['company'], R[f])); continue
        ids = {p['id'].lower() for p in R[f]}
        for j in js:
            if any(i in j['url'].lower() for i in ids): j['link_state'] = 'open'; j['link_checked'] = today; n += 1
            else: print('NOT ON THE LIST, open the page to be sure: %s | %s | %s' % (j['id'], j['company'], j['url']))
    save(d, J); print('%d saved jobs are still on their company list' % n)

if __name__ == '__main__':
    a = sys.argv[1:]
    opt = lambda k, v: int(a[a.index(k) + 1]) if k in a else v
    if len(a) < 3: print(__doc__)
    elif a[0] == 'run': run(a[1], a[2], opt('--show', 15))
    elif a[0] == 'judge': judge(a[1], a[2], a[3])
    elif a[0] == 'plan': plan(a[1], a[2], opt('--n', 25))
    elif a[0] == 'discover': discover(a[1], a[2])
    elif a[0] == 'open': still_open(a[1], a[2])
