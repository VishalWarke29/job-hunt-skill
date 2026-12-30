"""Set up a made-up person from start to end and check what comes out."""
import json, pathlib, re, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SETUP = ROOT / "scripts" / "setup.py"


def run(*args):
    r = subprocess.run([sys.executable, str(SETUP), *map(str, args)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return r.stdout


def make(tmp_path):
    run("example", tmp_path / "answers.json")
    run("init", tmp_path / "answers.json", tmp_path / "hub")
    return tmp_path / "hub"


def test_setup_has_no_problems(tmp_path):
    assert "0 problem(s)" in run("check", make(tmp_path))


def test_new_hub_is_complete(tmp_path):
    hub = next(p for p in make(tmp_path).iterdir() if p.is_dir())
    for name in ("index.html", "config/user.json", "context/profile.md", "resume/main.tex", "data/jobs.json", "tools/runbook.md"):
        assert (hub / name).exists(), name
    json.loads((hub / "config/user.json").read_text())


def test_task_prompts_have_no_leftover_blanks(tmp_path):
    hub = make(tmp_path)
    run("link", hub, "General", "slug=00000000-0000-0000-0000-000000000000", "url=https://example.com/hub")
    out = run("tasks", hub, "--contacts", "--inbox", "--closed", "--outreach")
    assert out.strip() and "{{" not in out


def test_page_has_every_section():
    page = (ROOT / "assets/hub/index.html").read_text()
    for tab in ("today", "jobs", "linkedin", "messages", "emails", "answers", "more"):
        assert 'data-tab="%s"' % tab in page


def test_no_personal_data():
    bad = re.compile(r"[\w.+-]+@(gmail|outlook|yahoo|icloud)\.com|gh[pousr]_\w{20,}|sk-[A-Za-z0-9_-]{20,}")
    for f in ROOT.rglob("*"):
        if f.is_file() and ".git" not in f.relative_to(ROOT).parts and f.suffix in {".md", ".py", ".html", ".json", ".sh", ".js", ".tex"}:
            assert not bad.search(f.read_text(encoding="utf-8")), f


def test_resume_layout(tmp_path):
    """The body of a resume: newest job as given, what the company does, headline, no bold in points, no phone on a public copy."""
    hub = next(p for p in make(tmp_path).iterdir() if p.is_dir())
    code = """
import sys, json; sys.argv = ['jobhunt.py']; sys.path.insert(0, 'tools'); import jobhunt as J
main = open('resume/main.tex', encoding='utf-8').read(); spec = json.load(open('specs/Master.json', encoding='utf-8'))
spec['headline'] = 'Data Analyst | SQL'; spec['experience'][0]['bullets'][0] = r'Cut time \\\\textbf{40\\\\%} for \\\\textbf{12} stores.'
t = J.clean_body(main, spec); p = J.public_copy(t)
assert 'Grocery chain' in t and 'Data Analyst | SQL' in t.replace(chr(92) + 'cvsp ', ' ') and r'Cut time 40\\\\% for 12 stores.' in t and '%%' not in t
assert '555' in t and '555' not in p and 'alex@example.com' in p
"""
    r = subprocess.run([sys.executable, "-c", code.replace("\\\\\\\\", "\\\\").replace("\\\\", "\\")], cwd=hub, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr


def test_words_do_not_stick_together(tmp_path):
    """A second text reader must see the same words as the first one (real space characters in the PDF)."""
    import pytest, shutil
    pytest.importorskip("pypdf")
    if not shutil.which("xelatex"):
        pytest.skip("needs xelatex")
    hub = next(p for p in make(tmp_path).iterdir() if p.is_dir())
    r = subprocess.run([sys.executable, "tools/jobhunt.py", "resume", "resume/main.tex", "specs/Master.json", "out"], cwd=hub, capture_output=True, text=True)
    assert r.returncode == 0 and "stick together" not in r.stdout, r.stdout + r.stderr
    t = (hub / "resume/main.tex").read_text(encoding="utf-8")   # without the setting the builder must say so
    (hub / "bad.tex").write_text(t.replace("\\XeTeXinterwordspaceshaping=2", ""), encoding="utf-8")
    r = subprocess.run([sys.executable, "tools/jobhunt.py", "resume", "bad.tex", "specs/Master.json", "out2"], cwd=hub, capture_output=True, text=True)
    assert "stick together" in r.stdout + r.stderr, r.stdout + r.stderr
