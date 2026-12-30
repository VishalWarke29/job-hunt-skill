"""Every command named in SKILL.md is explained, and the newest ones are in the README and on the page."""
import pathlib, re

ROOT = pathlib.Path(__file__).resolve().parents[1]


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_every_command_is_explained():
    names = re.search(r"^Commands: (.+)\.$", read("SKILL.md"), re.M).group(1).split(", ")
    text = read("references/commands.md")
    assert len(names) > 30
    assert [n for n in names if f"**{n}" not in text] == []


def test_about_is_everywhere():
    for name in ("SKILL.md", "README.md", "references/commands.md"):
        assert "about" in read(name), name
    assert "`about fix" in read("README.md") and "`about referral" in read("README.md")
    assert "/job-hunt about" in read("assets/hub/index.html")
