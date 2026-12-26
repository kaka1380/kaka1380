"""Compose a GFM image. All lettering comes from the supplied outline table."""
import base64,io,json,sys,math,os,re
from PIL import Image
from calendar_data import root,tmp
from math import pi,cos,sin,tau
W,H=960,540
P=json.loads((tmp/'projection.json').read_text())
fonts=json.loads((root/'data'/'glyphs.json').read_text(encoding='utf-8-sig'))
size=int(sys.argv[1]) if __name__=='__main__' else 1920
outdir=root/os.getenv('SKY_OUT','assets')
outdir.mkdir(parents=True,exist_ok=True)
def glyphs(s,font,x,y,pt,space,fill,end=False):
    f=fonts[font];scale=pt/f['upm']
    advance=lambda ch:f['glyphs'][ch]['w']*scale+space
    if end:x-=sum(map(advance,s))-space
    out=f'<g fill="{fill}" transform="translate({x:.4f} {y:.4f}) scale({scale:.7f})">'
    pos=0
    for ch in s:
        if ch!=' ':
            d=f['glyphs'][ch]['d']
            out+=f'<path transform="translate({pos:.4f})" d="{d}"/>'
        pos+=advance(ch)/scale
    return out+'</g>'
def pt(a):return f'{a[0]:.5f} {a[1]:.5f}'
def line(p,q):return f'M{pt(p)}L{pt(q)}'
def path(d,width=1,op=1,extra=''):return f'<path fill="none" d="{d}" stroke-width="{width}" opacity="{op}" {extra}/>'
def dot(x,y,r,c):return f'<circle stroke="none" cx="{x}" cy="{y}" r="{r}" fill="{c}"/>'
def add(p,x,y):return p[0]+x,p[1]+y
def xhair(p,t):return line(add(p,-t,0),add(p,t,0))+line(add(p,0,-t),add(p,0,t))
def blueprint(color,dark):
    # Projected geometry stays below the transparent stone plate.
    grid={};edges={};empty=set()
    for c in P['days']:
        d,w=c['d'],c['w'];cell=[(d,w),(d+1,w),(d+1,w+1),(d,w+1)]
        for key,v in zip(cell,c['corners']):
            if not c['n'] or key not in grid:grid[key]=v['xy']
        if c['n']:continue
        empty.add((d,w))
        for i,j in zip(cell,cell[1:]+cell[:1]):
            e=tuple(sorted((i,j)));edges[e]=edges.get(e,0)+1
    o=f'<g fill="none" stroke="{color}">'
    def g(d,w):
        a=grid[0,0];b=grid[1,0];c=grid[0,1]
        return add(a,(b[0]-a[0])*d+(c[0]-a[0])*w,(b[1]-a[1])*d+(c[1]-a[1])*w)
    # Sparse construction lines and incomplete outer dimensions.
    corner=set();main='';sub='';cuts=''
    for (i,j),n in edges.items():
        corner.update([i,j])
        if n==1:main+=line(grid[i],grid[j])
        else:sub+=line(grid[i],grid[j])
    for d,w in sorted(corner):
        a=grid[d,w];t=.073 if (d+w)%3 else .119
        if w>7:
            cuts+=xhair(a,2.6)
            continue
        cuts+=line(g(d-t,w),g(d+t,w))+line(g(d,w-t),g(d,w+t))
    o+=path(main,.76,.69)+path(sub,.58,.40)+path(cuts,.82,.94)
    for d,w in [(1,1),(5,1),(3,4)]:
        if (d,w) not in empty:continue
        a=g(d+.5,w+.5)
        o+=path(line(g(d,w),g(d+1,w+1))+line(g(d+1,w),g(d,w+1)),.51,.47,'stroke-dasharray="3 3"')
        o+=f'<ellipse cx="{a[0]}" cy="{a[1]}" rx="9.3" ry="5.37" stroke-width=".68" opacity=".64"/>'
        o+=dot(*a,1.04,color)
    for a,b in [((-.23,-.45),(-.23,6.62)),((-.4,-.205),(4.47,-.205)),((7.24,.76),(7.24,5.98))]:
        o+=path(line(g(*a),g(*b)),.55,.52)
    for j in range(7):
        o+=path(line(g(-.34,j),g(-.068,j)),.58,.65)
        if j<6:
            for l in [.25,.5,.75]:
                o+=path(line(g(-.23,j+l),g(-.16,j+l)),.5,.64)
    for d,w,h in [(1,3,12),(2,3,39),(2,4,39),(3,3,39),(3,4,39),(4,2,19),(5,3,32),(6,4,43),(6,5,48),(4,5,44),(3,6,58)]:
        if (d,w) not in empty:continue
        a=g(d,w);b=add(a,0,-h)
        o+=path(line(a,b),.67,.7,'stroke-dasharray="3 2.5"')
        o+=path(xhair(b,2.5),.7,.9)
        if h>=18 and h!=39:
            o+=path(line(b,add(g(d+.71,w),0,-h))+line(b,add(g(d,w+.64),0,-h)),.67,.56)
    # Unbuilt elevation at the shore. Only corners and an interrupted roof trace.
    if (2,3) in empty:
        stamp=[add(g(d,w),0,-39) for d,w in [(2,3),(3,3),(3,4),(2,4)]]
        o+=path('M'+'L'.join(map(pt,stamp))+'Z',.79,.78,'stroke-dasharray="12 4 3 3"')
        o+=path(line(add(g(2,3),0,-46),add(g(3,3),0,-46))+line(add(g(3,3),0,-46),add(g(3,3),0,-57)),.51,.66)
    for c in P['days']:
        if c.get('tier')=='leaf':
            a=c['top']['xy']
            o+=path(line(a,add(a,0,-28)),.69,.86,'stroke-dasharray="2.8 3"')+path(xhair(add(a,0,-28),2.25),.73,.78)
    return o+'</g>'
def encode(img):
    b=io.BytesIO()
    img.save(b,format='WEBP',quality=94,method=6,alpha_quality=100)
    return 'data:image/webp;base64,'+base64.b64encode(b.getvalue()).decode()

def make(mode):
    dark=mode=='dark'
    plate=Image.open(tmp/f'{mode}{size}.png').convert('RGBA')
    bg,fg,guide,secondary,ag,blue=(('#0D1117','#e1e4e7','#819bb4','#9fb2c6','#c4d8ea','#368aff') if dark else ('#FFFFFF','#1d2d41','#7891a6','#496680','#6c8396','#123de1'))
    h=P['hero'];x,y=h['core']['xy'];cx,cy=h['cuts'][-1]['xy'];r=h['r']
    num=str(h['n'])
    # Only the sculpture has alpha. The grid, type and orbit never enter this mask.
    o=f'''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="960" height="540" viewBox="0 0 960 540">
<defs><image id="stone" width="960" height="540" xlink:href="{encode(plate)}"/>
<mask id="silhouette" maskUnits="userSpaceOnUse" x="0" y="0" width="960" height="540" style="mask-type:alpha"><use xlink:href="#stone"/></mask>
<linearGradient id="silver" x1="0" y1="0" x2="1" y2="0">
<stop stop-color="#c5dfff" stop-opacity="0"/><stop offset=".42" stop-color="#deefff" stop-opacity=".34"/><stop offset=".52" stop-color="#f5fbff"/><stop offset=".62" stop-color="#e6f4ff" stop-opacity=".39"/><stop offset="1" stop-color="#d3eaff" stop-opacity="0"/></linearGradient></defs>
<style>
@keyframes rake{{from{{transform:translateX(0px)}}to{{transform:translateX(1120px)}}}}
@keyframes precess{{0%,100%{{transform:rotate(-4deg)}}50%{{transform:rotate(4deg)}}}}
@keyframes tide{{0%,100%{{opacity:.49}}50%{{opacity:.89}}}}
.rake{{animation:rake 14s linear -6.6s infinite}}
.orbit{{animation:precess 19s ease-in-out -3s infinite;transform-origin:{x:.6f}px {y:.6f}px}}
.silk{{animation:tide 8s ease-in-out -1.6s infinite}}
@media (prefers-reduced-motion: reduce){{.rake,.orbit,.silk{{animation:none!important}}.rake{{display:none}}.silk{{opacity:.73}}}}
@media (max-width:520px){{
  .credit{{transform-origin:52px 72px;transform:scale(1.28)}}
  .sub{{transform-origin:54px 94px;transform:translateY(6px) scale(1.53)}}
  .date{{transform-origin:907px 500px;transform:translateY(6px) scale(1.48)}}
  .peak{{transform-origin:{cx+76:.4f}px {cy:.4f}px;transform:scale(1.34)}}
}}
</style>
<rect width="960" height="540" fill="{bg}"/>'''
    o+=blueprint(guide,dark)
    if P['active']:
        # The near/far partition is the zero-depth plane of the projected spatial circle.
        coords=P['orbit']
        pts=coords[:91]
        front='M'+'L'.join(map(pt,pts))
        back='M'+'L'.join(map(pt,coords[90:]))
        o+=f'<g id="far-arc" stroke="{ag}" class="orbit">'+path(back,.78,.67)+'</g>'
        o+='<use xlink:href="#stone"/>'
        o+=f'<g mask="url(#silhouette)"><g class="rake" opacity="{.184 if dark else .222}"><path d="M-61 0H77V540H-61Z" fill="url(#silver)" transform="skewX(-11)"/></g></g>'
        o+=f'<g id="near-arc" stroke="{ag}" class="orbit">'+path(front,1,.95)+dot(*pts[19],1.58,ag)+'</g>'
        # Extension marks refer to the actual split planes and cable positions.
        o+=f'<g stroke="{secondary}" class="silk">'
        for sign in [-1,1]:
            for j in [2,4]:
                px,py=h['cuts'][j]['xy']
                a=(px+sign*r*1.56,py)
                o+=path(line(add(a,0,-9),add(a,0,12)),.66,.88,'stroke-dasharray="2.2 2.6"')+path(line(add(a,-3,0),add(a,3,0)),.66,.94)
        for c in P['days']:
            if c.get('rank') in (2,3):
                tx,ty=c['top']['xy']
                o+=path(line((tx,ty-1),(tx,ty-23)),.69,.72,'stroke-dasharray="2.7 3"')+path(line((tx-2,ty-23),(tx+2,ty-23)),.69)
        o+='</g>'
    # Three imprints only.
    o+='<g class="credit">'+glyphs(P['name'],'zodiak',52,72,35,-1.24,fg)+'</g>'
    o+='<g class="sub">'+glyphs('ELEVATION  //  12W','satoshi_med',54,94,9.2,1.73,secondary)+'</g>'
    if P['active']:
        marker=(cx+76,cy)
        o+=f'<g stroke="{secondary}">'+path(line((cx+3,cy),(cx+67,cy)),.63,.8,'stroke-dasharray="3 2.4"')+'</g>'
        o+=f'<g class="peak"><g stroke="{blue}">'+path(xhair(marker,5.3),1.56)+dot(*marker,1.5,blue)+'</g>'
        o+=glyphs(num,'satoshi_med',cx+87,cy+4.8,13.5,.43,fg)+'</g>'
    import datetime
    def date(s):
        dt=datetime.date.fromisoformat(s)
        return f'{dt.day:02} '+('JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC'.split()[dt.month-1])
    start=date(P['first'])+(' '+P['first'][:4] if P['first'][:4]!=P['last'][:4] else '')
    label=start+' — '+date(P['last'])+' '+P['last'][:4]+'     /     '+format(P['window_total'],',')+' CONTRIBUTIONS'
    o+='<g class="date">'+glyphs(label,'satoshi_med',907,500,9.45,1.07,secondary,True)+'</g>'
    o+='</svg>'
    still=re.sub(r'@keyframes rake.*?(?=@media \(max-width)', '.rake{display:none}.silk{opacity:.73}\n',o,flags=re.S)
    assert '@keyframes' not in still and '#still' not in o
    for key,body in [('',o),('-static',still)]:
        (outdir/f'skyline-{mode}{key}.svg').write_bytes(body.encode('utf8'))
    print(mode,len(o.encode()))
if __name__=='__main__':
    for mode in ('dark','light'):make(mode)







