"""Composite the true 3-D frames through the static SVG plates; encode RGB APNG."""
from pathlib import Path
import io, base64, json, re, math,sys
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from calendar_data import root,tmp
raw=tmp/'cinema'
dest=root/'cinema'
qa=root/'qa'/'gate3'
dest.mkdir(exist_ok=True)
qa.mkdir(exist_ok=True,parents=True)
def png(buf):return Image.open(io.BytesIO(buf)).convert('RGB')
def diff(a,b):
    v=np.abs(np.asarray(a).astype('i')-np.asarray(b))
    return dict(mae=round(float(v.mean()),7),max=int(v.max()),changed=int((v.max(axis=2)>0).sum()))
def film(browser,mode):
    cfg=json.loads((raw/f'{mode}.json').read_text())
    assert len(cfg['frames'])==25 and cfg['backend']=='OPTIX'
    w=cfg['size'];h=w*9//16
    page=browser.new_page(viewport={'width':w,'height':h})
    page.set_content('<body style="margin:0"><img width="100%" style="display:block"></body>')
    template=(root/'assets'/f'skyline-{mode}-static.svg').read_text()
    template=re.sub(r'data:image/webp;base64,[^"]+', 'PLATE',template)
    frames=[];sources=[]
    for index,pose in enumerate(cfg['frames']):
        f=raw/f'{mode}-{index:02}.png'
        sources.append(Image.open(f).convert('RGBA'))
        src='data:image/png;base64,'+base64.b64encode(f.read_bytes()).decode()
        theta=math.sin(pose['phase'])*3.2
        svg=template.replace('PLATE',src).replace('class="orbit"',f'class="orbit" transform="rotate({theta:.6f} {core[0]} {core[1]})"')
        dy=pose['tip'][1]-51
        svg=svg.replace('class="peak"',f'class="peak" transform="translate(0 {dy:.5f})"')
        # The extension line follows the crown tip.
        svg=svg.replace('stroke-dasharray="3 2.4"',f'transform="translate(0 {dy:.5f})" stroke-dasharray="3 2.4"')
        page.evaluate("""async svg=>{const img=document.images[0],u=URL.createObjectURL(new Blob([svg],{type:'image/svg+xml'}));img.src=u;await img.decode();await new Promise(requestAnimationFrame);URL.revokeObjectURL(u)}""",svg)
        frames.append(png(page.screenshot()))
    page.close()
    times=[167,167,166]*8
    out=dest/f'skyline-{mode}.apng'
    frames[0].save(out,format='PNG',save_all=True,append_images=frames[1:24],duration=times,loop=0,disposal=0,blend=0,compress_level=5)
    decoded=[]
    with Image.open(out) as f:
        assert f.n_frames==24 and f.info['loop']==0 and f.mode=='RGB'
        for i in range(f.n_frames):
            f.seek(i); decoded.append(f.convert('RGB'))
            assert f.info['duration']==times[i] and diff(decoded[-1],frames[i])['max']==0
    adj=[diff(decoded[i],decoded[(i+1)%24]) for i in range(24)]
    # Do not repeat frame zero at the end; inspect the actual wrap step as well as the rendered endpoint.
    ref=diff(frames[0],frames[24])
    report=dict(backend=cfg['backend'],device=cfg['device'],samples=cfg['samples'],size=[w,h],frames=24,unique=len({f.tobytes() for f in decoded}),duration_ms=sum(times),loop=0,bytes=out.stat().st_size,projection=cfg['frames'],rendered_rgba_24_vs_0=diff(sources[24],sources[0]),composite_24_vs_0=ref,wrap_23_to_0=adj[-1],mean_internal_step=float(np.mean([d['mae'] for d in adj[:-1]])),transitions=adj)
    assert report['unique']==24
    # Proof sheet of whole exposures and two magnified details, in playback order across the seam.
    page=browser.new_page(viewport={'width':1836,'height':966})
    cells=[]
    for idx in [0,4,8,12,16,20]:
        cells.append(f'<figure><img width="600" src="frame{idx}"><figcaption>{idx:02}  /  {sum(times[:idx])/1000:.3f} s</figcaption></figure>')
    for idx in [21,22,23,0,1,2]:
        cells.append(f'<figure class="detail"><img style="position:absolute;left:-663px;top:-42px" src="frame{idx}"><figcaption>{idx:02}</figcaption></figure>')
    body="""<style>*{margin:0;box-sizing:border-box}body{display:grid;grid-template-columns:repeat(6,1fr);grid-template-rows:338px 338px 252px;gap:9px;padding:10px;background:#242e3a}figure{grid-column:span 2;overflow:hidden;position:relative}figure.detail{grid-column:span 1}figcaption{position:absolute;bottom:5px;left:6px;background:#18212f;color:#f3f6f8;font:12px monospace;padding:3px 6px}</style>"""+''.join(cells)
    for i,im in enumerate(decoded):
        if f'frame{i}"' not in body:continue
        buf=io.BytesIO();im.save(buf,format='PNG')
        body=body.replace(f'frame{i}"','data:image/png;base64,'+base64.b64encode(buf.getvalue()).decode()+'"')
    page.set_content(body);page.evaluate('Promise.all(Array.from(document.images,x=>x.decode()))')
    page.screenshot(path=dest/f'{mode}-strip.png')
    page.close()
    (qa/f'loop-{mode}.json').write_text(json.dumps(report,indent=2))
    print(mode,report['bytes'],ref,adj[-1],report['mean_internal_step'],flush=True)
core=json.loads((tmp/'projection.json').read_text())['hero']['core']['xy']
with sync_playwright() as pw:
    b=pw.chromium.launch()
    for mode in sys.argv[1:] or ('dark','light'):film(b,mode)
    b.close()
