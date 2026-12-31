"""The email check: a short note passes, stiff or long emails do not, and older emails are shown as Drafted."""
import json, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
VISA = "On visa status: I can work here without sponsorship."
OPT = "If you'd rather not hear from me, just say so."
BODY = "\n\n".join(["Hi Sam,", "I'd like to work on the Data Engineer role at Northwind. I've built something close to it.",
    "At Lakeside Foods I moved the nightly sales load to an hourly one. Store teams could see stock before lunch, and late reports stopped. People stopped asking for the numbers by phone.",
    "I like this kind of work.", VISA, "Would this person own the loads from day one? My resume is attached.", OPT, "Thanks,\nAlex Example\n(555) 010-0199"])


def hub(tmp, **change):
    e = dict(to="sam@northwind.example", name="Sam Lee", title="CTO", company="Northwind", hub="US", group="role", role="Data Engineer", resume="r.pdf", subject="Data Engineer at Northwind",
             body=BODY, state="written", style="note", reason="r", reason_source="s", gmail_checked="2026-01-01", employers=["Lakeside", "Hillside", "Seaside"])
    e.update(change)
    for d in ("config", "data"): (tmp / d).mkdir()
    files = {"config/user.json": {"name": "Alex Example", "country": "US", "outreach": {"approval": "self", "optout": OPT, "visa_line": {"US": VISA}}}, "data/jobs.json": {"jobs": []},
             "data/email_list.json": {"people": []}, "data/outreach.json": {}, "data/outreach_queue.json": {"updated": "", "emails": [e]}}
    for k, v in files.items(): (tmp / k).write_text(json.dumps(v), encoding="utf-8")
    return tmp


def run(cmd, h): return subprocess.run([sys.executable, str(ROOT / "scripts/outreach.py"), cmd, str(h)], capture_output=True, text=True)


def test_short_note_passes(tmp_path):
    r = run("check", hub(tmp_path)); assert r.returncode == 0 and "0 to fix" in r.stdout, r.stdout + r.stderr


def test_praise_of_the_posting_is_stopped(tmp_path):
    r = run("check", hub(tmp_path, body=BODY.replace("I've built", "It stood out to me. I've built"))); assert r.returncode == 1 and "stood out to me" in r.stdout


def test_long_note_and_number_in_subject(tmp_path):
    r = run("check", hub(tmp_path, body=BODY.replace("I like this", "More words here. " * 40 + "I like this"), subject="Data Engineer: 40% faster at Northwind")); assert "words (35 to 125)" in r.stdout and "number in the subject" in r.stdout


def test_nothing_negative_and_few_numbers(tmp_path):
    r = run("check", hub(tmp_path, body=BODY.replace("I like this kind of work.", "I haven't used your warehouse yet. Loads ran 40% faster and 12 reports were cut."))); assert "says what the user lacks" in r.stdout and "2 numbers" in r.stdout


def test_a_copy_for_a_second_person_is_stopped(tmp_path):
    h = hub(tmp_path); p = h / "data/outreach_queue.json"; q = json.loads(p.read_text()); q["emails"].append(dict(q["emails"][0], to="kim@northwind.example", name="Kim Roe", body=BODY.replace("Hi Sam", "Hi Kim").replace("hourly", "live"))); p.write_text(json.dumps(q))
    r = run("check", h); assert r.returncode == 1 and "the same as the one to kim@northwind.example" in r.stdout


def test_the_users_own_rules(tmp_path):
    h = hub(tmp_path); p = h / "config/user.json"; u = json.loads(p.read_text()); u["outreach"].update(optout="", avoid=["Lakeside"], must=["ready to relocate"], words=[200, 300]); p.write_text(json.dumps(u))
    out = run("check", h).stdout; assert 'must not say "Lakeside"' in out and 'must say "ready to relocate"' in out and "words (200 to 300)" in out and "opt-out" not in out


def test_opt_out_line_stays(tmp_path):
    r = run("check", hub(tmp_path, body=BODY.replace(OPT, "Thanks."))); assert "opt-out line is missing" in r.stdout


def test_older_email_is_drafted(tmp_path):
    (tmp_path / "a").mkdir(); (tmp_path / "b").mkdir()
    assert '"Ready to send"' in run("rows", hub(tmp_path / "a")).stdout and '"Drafted"' in run("rows", hub(tmp_path / "b", style="")).stdout
