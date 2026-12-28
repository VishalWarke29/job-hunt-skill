"""The ATS review gives the same score for the same words, and never tells the user to add a skill they do not have."""
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import ats_review as A, posting_lines as PL

POSTING = '## Responsibilities\n' + ''.join(f'- {x}\n' for x in ('Build APIs in Python', 'Run Docker in production', 'Write SQL reports', 'Own services in Go and Terraform')) + '## Requirements\n' + ''.join(f'- {x}\n' for x in ('Strong Python skills', 'Experience with PostgreSQL', 'Experience with Kafka', 'Clear writing')) + '## Nice to have\n- Experience with GraphQL\n'
USER = {'email': 'sam@example.com', 'phone': '+1 555 010 0199', 'skills_held': ['Python', 'Docker', 'SQL', 'PostgreSQL', 'Kafka']}
SPEC = {'summary': 'Backend engineer in Python.', 'experience': [{'company': 'Acme', 'title': 'Backend Engineer', 'dates': '2024 -- 2025'}]}
TEXT = 'Sam Lee\n+1 555 010 0199 | sam@example.com\nSummary\nBackend engineer in Python.\nExperience\nBackend Engineer\nAcme 2024 – 2025\nBuilt Python APIs on PostgreSQL with Docker and SQL.\nTechnical Skills\nPython\nEducation\nBSc\n' + 'word ' * 220

def run(monkeypatch, role='Backend Engineer II', match=80, text=TEXT):
    class R:
        def __init__(s, o): s.stdout = o
    monkeypatch.setattr(A.subprocess, 'run', lambda c, **k: R('Pages:   1\n' if c[0] == 'pdfinfo' else text))
    return A.review('x.pdf', {'role': role, 'resume_match': {'resume_match': match}}, SPEC, POSTING, USER, 'He likes to go and run.')

def test_same_input_same_score(monkeypatch):
    a, b = run(monkeypatch), run(monkeypatch)
    assert a == b and a['score'] == round(sum(x for x, _ in a['parts'].values())) and a['parts']['reads'] == [20, 20] and a['parts']['title'] == [10, 10]

def test_add_holds_only_skills_the_user_has(monkeypatch):
    r = run(monkeypatch)
    assert r['add'] == ['Kafka'] and {'Go', 'Terraform', 'GraphQL'} <= set(r['gaps'])

def test_more_words_raise_the_score_and_a_broken_file_lowers_it(monkeypatch):
    base = run(monkeypatch)['score']
    assert run(monkeypatch, text=TEXT + ' Kafka')['score'] > base > run(monkeypatch, text=TEXT.replace('sam@example.com', '').replace('Acme', ''))['score']

def test_the_users_list_decides_what_is_held():
    held = {n for n, _, h in PL.held_words('## Experience\nReady to go and help.', USER) if h}
    assert held == set(USER['skills_held'])
