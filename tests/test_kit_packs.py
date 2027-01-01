import base64, json, pathlib, subprocess, sys
S = pathlib.Path(__file__).resolve().parents[1] / 'scripts'

def test_letters_move_into_packs_and_unused_ones_go(tmp_path):
    for d in ('data', 'cover_letters', 'packs'): (tmp_path / d).mkdir()
    pdf = b'%PDF-1.5 letter'
    for n in ('a.pdf', 'b.pdf'): (tmp_path / 'cover_letters' / n).write_bytes(pdf)
    (tmp_path / 'data/jobs.json').write_text(json.dumps({'jobs': [{'id': '1', 'status': 'Kit ready', 'cover_file': 'a.pdf'}, {'id': '2', 'status': 'Closed', 'cover_file': 'b.pdf'}]}))
    (tmp_path / 'ls.json').write_text(json.dumps(['cover_letters/a.pdf', 'cover_letters/b.pdf', 'index.html']))
    r = subprocess.run([sys.executable, str(S / 'kit_packs.py'), 'pack', str(tmp_path), '--files', str(tmp_path / 'ls.json')], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    out = json.loads(r.stdout); packs = json.loads((tmp_path / 'data/jobs.json').read_text())['packs']
    assert out['remove'] == ['cover_letters/a.pdf', 'cover_letters/b.pdf'] and list(packs) == ['cover_letters/a.pdf']
    assert base64.b64decode(json.loads((tmp_path / packs['cover_letters/a.pdf']).read_text())['a.pdf']) == pdf

def test_a_pack_that_was_not_saved_first_stops(tmp_path):
    (tmp_path / 'data').mkdir(); (tmp_path / 'data/jobs.json').write_text('{"jobs": []}')
    (tmp_path / 'ls.json').write_text(json.dumps(['packs/letters_00.json']))
    r = subprocess.run([sys.executable, str(S / 'kit_packs.py'), 'pack', str(tmp_path), '--files', str(tmp_path / 'ls.json')], capture_output=True, text=True)
    assert r.returncode != 0 and 'STOP' in r.stderr
