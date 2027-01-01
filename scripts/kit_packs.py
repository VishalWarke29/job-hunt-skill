#!/usr/bin/env python3
"""Keeps a job page under its limit of 512 files: cover letters go into a few pack files, resumes stay single files.

  kit_packs.py pack <hub folder> --files <saved list_files answer>

Work folder: data/jobs.json, every packs/letters_*.json of the page (save them first), and the cover letter PDFs to add in cover_letters/.
It puts each local PDF of cover_letters/ into its pack (packs/letters_00.json to letters_15.json, {file name: PDF as base64}), drops letters that
no open or applied job uses, writes the list of packed letters to "packs" in data/jobs.json, and prints what to publish and what to remove.
The page looks for cover_letters/<name> first and then in the pack, so a letter rebuilt as a single file always wins until the next pack.
Publish the packs, data/jobs.json and the removals in ONE call. Never publish a pack that was not read from the page first: it would lose letters.
"""
import base64, glob, json, os, sys
N = 16
base = lambda p: os.path.basename(str(p or ''))
slot = lambda name: 'packs/letters_%02d.json' % (sum(map(ord, name)) % N)   # index.html uses the same sum
def pack(root, files):
    F = json.load(open(files))
    if isinstance(F, list) and F and isinstance(F[0], dict) and 'text' in F[0]: F = json.loads(F[0]['text'])
    if isinstance(F, dict): F = F['files']
    live = {f['path'] if isinstance(f, dict) else f for f in F}
    missing = [p for p in live if p.startswith('packs/') and not os.path.exists(os.path.join(root, p))]
    if missing: sys.exit('STOP: save these packs from the page first: ' + ', '.join(sorted(missing)))
    jp = os.path.join(root, 'data/jobs.json'); D = json.load(open(jp))
    used = {base(j.get('cover_file')) for j in D['jobs'] if j.get('status') not in ('Closed', 'Skipped', 'Rejected')}
    P = {slot_: {} for slot_ in ('packs/letters_%02d.json' % i for i in range(N))}; before = {}
    for p in P:
        f = os.path.join(root, p)
        if os.path.exists(f): P[p] = json.load(open(f)); before[p] = json.dumps(P[p], sort_keys=True)
    for f in glob.glob(os.path.join(root, 'cover_letters', '*.pdf')):
        b = open(f, 'rb').read()
        if b[:4] != b'%PDF': sys.exit('STOP: not a PDF: ' + f)
        P[slot(base(f))][base(f)] = base64.b64encode(b).decode()
    for p in P: P[p] = {n: v for n, v in sorted(P[p].items()) if n in used}
    os.makedirs(os.path.join(root, 'packs'), exist_ok=True); send = []
    for p, v in P.items():
        if json.dumps(v, sort_keys=True) != before.get(p): json.dump(v, open(os.path.join(root, p), 'w')); send.append(p)
    D['packs'] = {'cover_letters/' + n: p for p, v in P.items() for n in v}
    json.dump(D, open(jp, 'w'), ensure_ascii=False)
    out = sorted(x for x in live if x.startswith('cover_letters/') and (x in D['packs'] or base(x) not in used))
    print(json.dumps({'publish': send + ['data/jobs.json'], 'remove': out, 'letters': len(D['packs']), 'files_after': len(live) - len(out) + len([p for p in send if p not in live])}, indent=1))
if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) < 4 or a[0] != 'pack' or a[2] != '--files': print(__doc__); sys.exit(2)
    pack(a[1], a[3])
