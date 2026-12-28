import json,re,sys,collections
import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from vocab import V
NOT_FACTS=re.compile(r'gap|not held|do not|planned|open question|rule|preference|not usable|conflict',re.I)
def facts(profile):
    """The parts of context/profile.md that state what the user has done (rules, preferences and open questions are left out)."""
    out=[];keep=False
    for ln in (profile or '').split('\n'):
        m=re.match(r'^#+ (.+)$',ln)
        if m: keep=not NOT_FACTS.search(m.group(1)); continue
        if keep and not re.search(r'\bplanned\b|not set',ln,re.I): out.append(ln)
    return '\n'.join(out)
def held_words(profile,user):
    have={str(x).lower() for x in (user or {}).get('skills_held',[])}
    if have: return [(n,re.compile(r,re.I),n.lower() in have) for n,r in V]   # the user's own list decides: reading the context text took "go to" for the language Go
    f=facts(profile)
    return [(n,re.compile(r,re.I),bool(re.search(r,f,re.I))) for n,r in V]
SEC=[('nice',r'nice to have|preferred|bonus|good to have|strong plus|desirable|plus\b'),
     ('req',r'requirement|required|qualification|who they want|who you are|what they ask|must[- ]have|looking for|what they look for|essential|you (have|are|bring)|about you|skills'),
     ('duty',r'responsibilit|what you|the role|^role|about the role|problems|you will|work on|the job|day to day|opportunity|overview'),
     ('stack',r'stack')]
def sect(h,loose=False):
    h=h.lower()
    if re.search(r'interview|benefit|perk|company|page state|header|how to apply|not stated|not on the page|application form|compensation|hiring process|how (they|we) work|why join|process|source|listing|visa|conditions|place|level|pay|culture|training|cohort|start',h) and not re.search(r'look for in interviews',h): return None
    for k,rx in SEC:
        if re.search(rx,h): return k
    return 'duty' if loose else None
PH=[(r'\b(in[- ]person|on[- ]?site|relocat|hybrid|office|days a week|per week|time ?zone|9 ?am|hours)\b','skip','Condition (place or hours): your answer, not a resume item'),
    (r'visa|sponsor|work authori[sz]ation|citizen|clearance|right to work','skip','Condition (work authorization): answered on the form'),
    (r'work ethic|curio|humble|passion(?!.*open source)|team player|thrives|grit|hungry|low[- ]ego|kind\b|driven|attitude|learns? fast|fast learner|quick learner|high agency|bias (for|to) action|scrappy|taste|care about|excited|motivat|ambitio|resilien','skip','A trait the resume cannot prove'),
]
PH=[(re.compile(a,re.I),b,c) for a,b,c in PH]
def parse(t,loose=False):
    rows=[];cur=None
    for ln in t.split('\n'):
        mi=re.match(r'^(Responsibilities|Requirements|Qualifications|Must[- ]haves?|Who they want|What they (want|look for)|Nice to have|Bonus|Preferred|Role|What you would do)[^:]{0,25}:\s*(.+)$',ln,re.I)
        if mi:
            body=mi.group(3); stack=None
            ms=re.search(r'\bStack: (.+)$',body)
            if ms: stack=ms.group(1); body=body[:ms.start()]
            hk=mi.group(1).lower(); kk='nice' if re.search(r'nice|bonus|preferred',hk) else 'duty' if re.search(r'responsib|role|would do',hk) else 'req'
            for part in re.split(r';\s*',body):
                part=part.strip().rstrip('.')
                if len(part)>8: rows.append((kk,part))
            if stack: rows.append(('stack',stack.strip()))
            continue
        m=re.match(r'^##+ (.+)$',ln)
        if m: cur=sect(m.group(1),loose); continue
        m=re.match(r'^\s*[-*] (.+)$',ln)
        if not m or not cur: 
            if cur=='stack' and ln.strip() and not m: rows.append(('stack',ln.strip()))
            continue
        x=m.group(1).strip(); k=cur
        if re.match(r'(nice to have|bonus|preferred|plus)\b',x,re.I): k='nice'
        if len(x)>8: rows.append((k,x))
    return rows
def tex(s): return re.sub(r'\\textbf\{([^}]*)\}',r'\1',s).replace('\\','')
def review(t,sp,profile='',user=None,rules=None):
    """rules: config/match_rules.json, [[regex, "Strong"|"Partial"|"Missing", "line of true evidence"], ...], the user's own answers for soft requirements."""
    user=user or {}; VR=held_words(profile,user); yrs=user.get('years_experience')
    PHU=PH+[(re.compile(a,re.I),b,c) for a,b,c in (rules or [])]
    pts=[(e['company'],tex(b)) for e in sp.get('experience',[]) for b in e.get('bullets',[])]+[(p.get('name','').split(' -- ')[0],tex(b)) for p in sp.get('projects',[]) or [] for b in p.get('bullets',[])]
    summ=tex(sp.get('summary','')); skills=tex(' '.join(b for a,b in sp.get('skills',[])) if sp.get('skills') and isinstance(sp['skills'][0],(list,tuple)) else json.dumps(sp.get('skills','')))+' '+' '.join(tex(e.get('tech','')) for e in sp.get('experience',[]))+' '+' '.join(tex(p.get('stack','')) for p in sp.get('projects',[]) or [])
    out=[];nreq=0
    P=parse(t)
    if len(P)<8: P=parse(t,True)
    for k,x in P:
        H=[(n,r) for n,r,h in VR if h and r.search(x)]; G=[n for n,r,h in VR if not h and r.search(x)]
        w={'req':'high','duty':'high','nice':'meaningful','stack':'high'}[k]
        if k=='req':
            nreq+=1
            if nreq<=3: w='critical'
        row={'requirement':x[:200],'from':{'req':'requirements','duty':'duties','nice':'nice to have','stack':'stack'}[k],'weight':w}
        ym=re.search(r'(\d+)\s*\+?\s*(?:(?:to|-|–)\s*\d+\s*\+?\s*)?years?',x)
        if ym and int(ym.group(1))<15 and not H and yrs is not None:
            n=int(ym.group(1)); st='Strong' if n<=yrs else 'Partial' if n<=yrs+1 else 'Missing'
            row.update(match=st,held=st!='Missing',on_resume=st!='Missing',shown_in='point' if st!='Missing' else None,evidence='The user has about %s years; the posting asks for %d+'%(yrs,n)); out.append(row); continue
        if H or G:
            best=None;bs=0;shown=[];sk=[]
            for n,r in H:
                if any(r.search(b) for c,b in pts) or r.search(summ): shown.append(n)
                elif r.search(skills): sk.append(n)
            for c,b in pts:
                s=sum(1 for n,r in H if r.search(b))
                if s>bs: bs=s;best=(c,b)
            st='Strong' if H and not G else 'Partial' if H else 'Missing'
            if ym and yrs is not None and int(ym.group(1))>yrs and st=='Strong': st='Partial'
            row.update(match=st,held=bool(H),on_resume=bool(shown or sk),shown_in='point' if shown else 'skills' if sk else None,terms=[n for n,r in H],missing_terms=G,not_shown=[n for n,r in H if n not in shown and n not in sk],skills_only=sk)
            nh=len(H);ng=len(G); row['fit']=round(nh/(nh+ng),2) if nh+ng else 0; row['credit']=round((len(shown)+0.7*len(sk))/(nh+ng),2) if nh+ng else 0
            row['evidence']=(best[0]+': '+best[1][:110]) if best else ('Skills line: '+', '.join(sk) if sk else ('Summary' if shown else 'Not on the resume'))
            out.append(row); continue
        for rx,st,ev in PHU:
            if rx.search(x):
                if st=='skip': row.update(match='Not scored',held=None,on_resume=None,weight='none',evidence=ev)
                else:
                    row.update(match=st,held=st!='Missing',on_resume=st!='Missing',shown_in='point' if st!='Missing' else None,evidence=ev)
                break
        else: row.update(match='Judge by reading',held=None,on_resume=None,weight='none',proposed_weight=w,evidence='The automatic pass cannot judge this line: read the context, rate it Strong, Partial or Missing and give it its weight')
        out.append(row)
    return out
if __name__=='__main__':
    print('Use resume_match.py; this file only builds the rows.')
