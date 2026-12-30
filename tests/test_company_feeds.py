import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'scripts'))
import company_feeds as F


def test_feed_links():
    assert F.feed_of('https://jobs.ashbyhq.com/acme/123') == ('ashby', 'acme')
    assert F.feed_of('https://job-boards.greenhouse.io/acme/jobs/1') == ('greenhouse', 'acme')
    assert F.feed_of('https://jobs.lever.co/acme') == ('lever', 'acme')
    assert F.feed_of('https://acme.wd5.myworkdayjobs.com/x') is None


def test_places():
    assert F.fits_place('US', 'San Francisco, CA')
    assert F.fits_place('India', 'Bengaluru, India')
    assert F.fits_place('Europe and UK', 'London, United Kingdom')
    assert not F.fits_place('US', 'Berlin, Germany')


def test_titles_and_years():
    ok = lambda t: bool(F.ROLE.search(t)) and not F.OUT.search(t)
    assert ok('Software Engineer, New Grad') and ok('Data Analyst') and ok('Founding Engineer')
    assert not ok('Senior Software Engineer') and not ok('Founding GTM') and not ok('Software Engineer III')
    assert F.years('You have 3-5 years of experience') == (3, 3)
    assert F.years('No number here') is None
