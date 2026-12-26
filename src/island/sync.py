"""Fetch the public contribution calendar, validate a complete window and stage a local update.
The only network call here is a read-only GraphQL query. Remote publication belongs to Actions.
"""
import datetime as dt
import base64, json, sys, subprocess, os, xml.etree.ElementTree as ET
from pathlib import Path
from calendar_data import root
query="""query { user(login:"RMvdesi") { login contributionsCollection {
  contributionCalendar { weeks { contributionDays { date contributionCount } } }
} } }"""
paths=['assets/skyline-'+mode+suffix+'.svg' for mode in ('dark','light') for suffix in ('','-static')]
paths+=['data/window.json']
def payload(raw,through=None):
    if raw.get('errors'):raise ValueError('GraphQL did not return a complete result')
    user=raw['data']['user']
    if user['login'].lower()!='rmvdesi':raise ValueError('Unexpected user')
    weeks=user['contributionsCollection']['contributionCalendar']['weeks']
    daily={}
    for w in weeks:
        for d in w['contributionDays']:
            day=dt.date.fromisoformat(d['date'])
            n=d['contributionCount']
            if day in daily or type(n) is not int or n<0:raise ValueError('Bad daily data')
            daily[day]=n
    end=through or max(daily)
    values=[end-dt.timedelta(days=k) for k in reversed(range(84))]
    if any(d not in daily for d in values):raise ValueError('Incomplete 84-day calendar')
    days=[dict(date=d.isoformat(),contributionCount=daily[d]) for d in values]
    cut=[dict(contributionDays=days[k:k+7]) for k in range(0,84,7)]
    obj={'data':{'user':{'login':'RMvdesi','contributionsCollection':{'contributionCalendar':{'weeks':cut}}}}}
    return (json.dumps(obj,separators=(',',':'))+'\n').encode()
def fetch(target):
    blob=subprocess.check_output(['gh','api','graphql','--hostname','github.com','-f','query='+query],cwd=root)
    yesterday=dt.datetime.now(dt.timezone(dt.timedelta(hours=8))).date()-dt.timedelta(days=1)
    val=payload(json.loads(blob),yesterday)
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(val)
def validate(base):
    for name in paths[:-1]:
        raw=(base/name).read_bytes()
        assert len(raw)<=1800000
        doc=ET.fromstring(raw)
        assert doc.get('viewBox')=='0 0 960 540' and b'#still' not in raw
        for el in doc.iter():
            assert el.tag.split('}')[-1] not in {'text','script','foreignObject'}
            assert all(not k.endswith('href') or val.startswith(('#','data:image/')) for k,val in el.attrib.items())
        if name.endswith('-static.svg'):assert b'@keyframes' not in raw
        else:assert b'prefers-reduced-motion: reduce' in raw
def prepare(repo,branch,oid):
    validate(root)
    staged=subprocess.check_output(['git','diff','--cached','--name-only','--'],cwd=root,text=True).splitlines()
    if not staged or not set(staged)<=set(paths):raise ValueError('Unexpected staged file set')
    files=[dict(path=f,contents=base64.b64encode((root/f).read_bytes()).decode('ascii')) for f in sorted(staged)]
    # Emit a request only. A stale branch tip makes the hosted commit fail atomically.
    mutation='mutation($change:CreateCommitOnBranchInput!){createCommitOnBranch(input:$change){commit{oid}}}'
    change=dict(branch=dict(repositoryNameWithOwner=repo,branchName=branch),expectedHeadOid=oid,
        message={'headline':'Refresh 12-week marble skyline'},fileChanges={'additions':files})
    return {'query':mutation,'variables':{'change':change}}
if __name__=='__main__':
    action=sys.argv[1]
    if action=='fetch':fetch(Path(sys.argv[2]))
    elif action=='validate':validate(root)
    elif action=='prepare':print(json.dumps(prepare(*sys.argv[2:])))
    elif action=='compact':
        dest=root/'data/window.json'
        dest.write_bytes(payload(json.loads((root/'data/rmvdesi-snapshot.json').read_text(encoding='utf-8-sig'))))
    else:raise SystemExit('unknown command')
