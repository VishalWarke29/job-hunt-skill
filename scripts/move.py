#!/usr/bin/env python3
"""Move a job hunt to another account, or restore a backup. Python standard library only.

  move.py unpack <folder> <backup.zip> [...]        check the backup files of all hubs and rebuild one ready-to-publish folder per hub
  move.py list <folder> "<hub>"                     the files to publish for that hub, in calls of at most 100 files
  move.py relink <folder>                           after `setup.py link` saved every new slug and url: replace the old ones everywhere
  move.py tasks <folder>                            print the scheduled tasks with the new slugs: name, times, model, on or off, full prompt
  move.py verify <folder> "<hub>" <listing.json>    compare the live hub (saved list_files answer) with the folder, file by file
  move.py pack <hub folder> <tracking.json> <out>   make the same backup files without the page button (tracking.json: {id: document})

Order in the new account: unpack, publish each hub, setup.py link, relink, publish the changed files, tracking, tasks, verify.
Nothing is guessed: a missing or damaged file stops the restore and is named.
"""
import datetime, hashlib, json, os, sys, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import setup as S
TEXT = ('.json', '.md', '.tex', '.txt'); LIMIT = 25_000_000
sha = lambda b: hashlib.sha256(b).hexdigest()
def walk(d): return sorted(os.path.relpath(os.path.join(p, f), d).replace(os.sep, '/') for p, _, fs in os.walk(d) for f in fs if not f.startswith('.'))
def body(p):
    with open(p, 'rb') as f: return f.read()
def safe(n):
    if n.startswith(('/', '\\')) or '..' in n.split('/') or ':' in n or '\\' in n: sys.exit('STOP: unsafe path in the backup: ' + n)
    return n
def unpack(root, zips):
    if os.path.isdir(root) and os.listdir(root): sys.exit('STOP: %s is not empty. Use a new folder.' % root)
    H = {}
    for z in zips:
        try: Z = zipfile.ZipFile(z); bad = Z.testzip(); m = json.loads(Z.read('manifest.json'))
        except Exception as e: sys.exit('STOP: %s is not a readable backup (%s). Make it again on the hub page.' % (z, e))
        if bad: sys.exit('STOP: %s is damaged at %s. Save that part again.' % (z, bad))
        if m.get('kind') != 'job-hunt backup': sys.exit('STOP: %s is not a job-hunt backup' % z)
        h = H.setdefault(m['country'], {'made': m['made'], 'm': m, 'parts': {}})
        if h['made'] != m['made']: sys.exit('STOP: the parts for %s come from two different backups. Use the parts of one.' % m['country'])
        h['parts'][m['part']] = Z
    for c, h in H.items():
        miss = [i for i in range(1, h['m']['parts'] + 1) if i not in h['parts']]
        if miss: sys.exit('STOP: part %s of %d is missing for %s.' % (', '.join(map(str, miss)), h['m']['parts'], c))
    old = {}
    for c, h in H.items():
        d = os.path.join(root, S.folder(c)); want = {f['path']: f for f in h['m']['files']}; seen = 0
        for Z in h['parts'].values():
            for n in Z.namelist():
                if n in ('manifest.json', 'tracking.json') or n.endswith('/'): continue
                b = Z.read(n); w = want.get(safe(n))
                if not w or w['sha256'] != sha(b): sys.exit('STOP: %s in the %s backup does not match its check number' % (n, c))
                p = os.path.join(d, *n.split('/')); os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, 'wb') as f: f.write(b)
                seen += 1
        if seen != len(want): sys.exit('STOP: %s has %d of %d files' % (c, seen, len(want)))
        u = S.rd(d + '/config/user.json'); S.page(d, u['hubs'][c]['title'])
        t = json.loads(h['parts'][1].read('tracking.json')); td = os.path.join(root, '_tracking', S.folder(c))
        for k, v in t.items(): S.wr(os.path.join(td, safe(k) + '.json'), v)
        S.wr(os.path.join(td, '_index.json'), sorted(t)); old[c] = {k: h['m']['hub'].get(k, '') for k in ('slug', 'url')}
        print('%s: %d files and %d tracked roles, all checked. Backup made %s.' % (u['hubs'][c]['title'], seen, len(t), h['made']))
        if h['m'].get('lost'): print('  not in the old hub either: ' + ', '.join(h['m']['lost']))
        for x in u['hubs']:
            if x not in H: print('  WARNING: the settings also name a hub for %s, but there is no backup of it here. Ask for it before you go on.' % x)
    S.wr(os.path.join(root, '_old.json'), old)
    # empty the ids of the old account, so nothing is ever written to it by mistake
    for c, (d, u) in S.hubs(root).items():
        for x in u['hubs'].values(): x['slug'] = ''; x['url'] = ''
        S.wr(d + '/config/user.json', u)
def listing(root, c):
    d, u = pick(root, c); F = walk(d); first = [f for f in F if not f.endswith('.pdf')]; pdf = [f for f in F if f.endswith('.pdf')]
    calls = [first] + [pdf[i:i + 100] for i in range(0, len(pdf), 100)]; h = u['hubs'][u['country']]
    print(json.dumps({'title': h['title'], 'icon': h.get('icon', 'briefcase'), 'capabilities': {'db': {}, 'downloads': {}}, 'files': len(F), 'folder': os.path.abspath(d), 'calls': calls}, indent=1, ensure_ascii=False))
def pick(root, c):
    H = S.hubs(root); c = c if c in H else S.country(c)
    if c not in H: sys.exit('STOP: no hub "%s". Hubs: %s' % (c, ', '.join(H)))
    return H[c]
def pairs(root):
    old = S.rd(os.path.join(root, '_old.json')); u = next(iter(S.hubs(root).values()))[1]; P = []
    for c, o in old.items():
        n = u['hubs'].get(c) or {}
        for k in ('url', 'slug'):
            if not n.get(k): sys.exit('STOP: the new %s of %s is not saved yet. Run setup.py link first.' % (k, c))
            if o.get(k) and o[k] != n[k]: P.append((o[k], n[k]))
    return P
def relink(root):
    P = pairs(root); done = []
    for c, (d, _) in S.hubs(root).items():
        for f in walk(d):
            if not f.endswith(TEXT): continue
            p = os.path.join(d, f); t = body(p).decode('utf-8'); n = t
            for a, b in P: n = n.replace(a, b)
            if n != t:
                with open(p, 'wb') as g: g.write(n.encode('utf-8'))
                done.append('%s: %s' % (c, f))
        done.append('%s: config/user.json' % c)
    print('Publish these files now:\n  ' + '\n  '.join(dict.fromkeys(done)))
def tasks(root):
    d = next(iter(S.hubs(root).values()))[0]; p = d + '/config/tasks.json'
    if not os.path.exists(p): sys.exit('No saved schedule (config/tasks.json). Use: setup.py tasks')
    P = pairs(root)
    for t in S.rd(p)['tasks']:
        s = json.dumps(t, ensure_ascii=False)
        for a, b in P: s = s.replace(a, b)
        t = json.loads(s); print('=== %s\ncron_expression: %s\nmodel: %s\n%s\n--- prompt\n%s\n' % (t['name'], t['cron'], t.get('model', 'any mid-size model'), 'notifications: %s\n' % json.dumps(t.get('notifications') or 'as the server sets them') + 'ON' if t.get('on') else 'OFF in the old account: do not create it unless the user asks', t['prompt']))
def verify(root, c, lp):
    d, u = pick(root, c); x = S.rd(lp)
    while isinstance(x, list) and x and 'text' in x[0]: x = json.loads(x[0]['text'])
    L = {f['path']: f.get('sha256') for f in (x['files'] if isinstance(x, dict) else x)}; F = {f: sha(body(os.path.join(d, f))) for f in walk(d)}
    miss = sorted(set(F) - set(L)); extra = sorted(set(L) - set(F)); diff = sorted(f for f in set(F) & set(L) if F[f] != L[f])
    for n, v in (('MISSING in the hub', miss), ('DIFFERENT', diff), ('only in the hub', extra)):
        if v: print('%s (%d): %s' % (n, len(v), ', '.join(v[:40])))
    print('%s: %d of %d files are the same' % (u['hubs'][u['country']]['title'], len(F) - len(miss) - len(diff), len(F)))
    sys.exit(1 if miss or diff else 0)
def pack(d, tp, out):
    u = S.rd(d + '/config/user.json'); c = u['country']; T = S.rd(tp); F = [f for f in walk(d) if f != 'index.html']; made = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
    L = []; P = [[]]; n = 0
    for f in F:
        b = body(os.path.join(d, f)); L.append({'path': f, 'size': len(b), 'sha256': sha(b)})
        if n + len(b) > LIMIT: P.append([]); n = 0
        P[-1].append(f); n += len(b) + 300
    os.makedirs(out, exist_ok=True)
    m = {'kind': 'job-hunt backup', 'version': 1, 'country': c, 'hub': u['hubs'][c], 'made': made, 'parts': len(P), 'files': L, 'lost': [], 'tracking': len(T)}
    for i, fs in enumerate(P, 1):
        p = os.path.join(out, '%s backup %s part %d of %d.zip' % (S.re.sub(r'[^A-Za-z0-9 _-]', '', u['hubs'][c]['title']), made[:10], i, len(P)))
        with zipfile.ZipFile(p, 'w', zipfile.ZIP_DEFLATED) as Z:
            Z.writestr('manifest.json', json.dumps({'part': i, **m}, indent=1, ensure_ascii=False))
            if i == 1: Z.writestr('tracking.json', json.dumps(T, indent=1, ensure_ascii=False))
            for f in fs: Z.write(os.path.join(d, f), f)
        print(p, round(os.path.getsize(p) / 1e6, 1), 'MB')
if __name__ == '__main__':
    a = sys.argv[1:]; C = {'unpack': (3, lambda: unpack(a[1], a[2:])), 'list': (3, lambda: listing(a[1], a[2])), 'relink': (2, lambda: relink(a[1])), 'tasks': (2, lambda: tasks(a[1])), 'verify': (4, lambda: verify(a[1], a[2], a[3])), 'pack': (4, lambda: pack(a[1], a[2], a[3]))}
    if not a or a[0] not in C or len(a) < C[a[0]][0]: print(__doc__); sys.exit(0 if not a else 1)
    C[a[0]][1]()
