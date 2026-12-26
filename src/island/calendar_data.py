"""The same 84 dates drive the quarry, the renderer and the imprint."""
import json,datetime,os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
tmp=root/'work'/os.getenv('SKY_RUN','island')
def read():
    u=json.loads(Path(os.getenv('SKY_SNAPSHOT',root/'data'/'window.json')).read_text(encoding='utf-8-sig'))['data']['user']
    raw=[day for week in u['contributionsCollection']['contributionCalendar']['weeks'] for day in week['contributionDays']][-84:]
    assert len(raw)==84
    start=datetime.date.fromisoformat(raw[0]['date'])
    days=[]
    for i,v in enumerate(raw):
        assert datetime.date.fromisoformat(v['date'])==start+datetime.timedelta(days=i)
        w,d=divmod(i,7)
        n=int(v['contributionCount'])
        z=([-2.03,-1.77,-1.57,-1.36,-1.18,-1,-.94][d]-.154*max(0,w-8)-.21*max(0,w-9))
        days.append(dict(date=v['date'],n=n,w=w,d=d,z=round(z,5)))
    ranks=sorted((v for v in days if v['n']),key=lambda v:(-v['n'],v['date']))
    for i,v in enumerate(ranks):
        v['rank']=i+1
        v['tier']=('hero','lantern','cap')[i] if i<3 else ('leaf' if v['n']<12 else 'stone')
        h=.065+.025*v['n'] if v['n']<12 else min(1.96,.106+.0295*v['n'])
        if i==1:h=2.31
        if i==2:h=2.075
        v['h']=round(h,4)
    return dict(name=u['login'],first=raw[0]['date'],last=raw[-1]['date'],window_total=sum(v['n'] for v in days),active=len(ranks),days=days)






