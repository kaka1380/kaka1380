"""Lossless 1:1 proof strips sampled from the actual APNGs. No new Blender run."""
from calendar_data import root
from PIL import Image
from pathlib import Path
import json,hashlib,numpy as np
def digest(im):return hashlib.sha256(im.tobytes()).hexdigest()
def measure(a,b):
    delta=abs(np.array(a,dtype=int)-np.array(b,dtype=int))
    return [round(float(delta.mean()),6),int(delta.max())]
def run():
    stats={}
    for mode in ('dark','light'):
        src=root/f'cinema/skyline-{mode}.apng'
        with Image.open(src) as ap:
            assert ap.n_frames==24 and ap.mode=='RGB' and ap.info['loop']==0
            frames=[];timing=[];strip=[]
            for n in range(ap.n_frames):
                ap.seek(n);timing.append(ap.info['duration'])
                im=ap.convert('RGB')
                frames.append(im)
                panel=Image.new('RGB',(1016,280),(32,44,57))
                for j,(x,y) in enumerate([(649,22),(422,273),(863,307)]):
                    panel.paste(im.crop((x,y,x+336,y+280)),(340*j,0))
                strip.append(panel)
        slow=root/f'cinema/{mode}-slow-strip.apng'
        strip[0].save(slow,format='PNG',save_all=True,append_images=strip[1:],duration=500,loop=0,blend=0,disposal=0,compress_level=5)
        with Image.open(slow) as f:
            assert f.n_frames==24 and f.info['loop']==0
            for i in range(24):
                f.seek(i);assert digest(f.convert('RGB'))==digest(strip[i]) and f.info['duration']==500
        steps=[measure(frames[i-1],frames[i])[0] for i in range(24)]
        stats[mode]=dict(unique=len(set(map(digest,frames))),loop_ms=sum(timing),slow_ms=12000,close=steps[0],others_range=[min(steps[1:]),max(steps[1:])],sha256=hashlib.sha256(src.read_bytes()).hexdigest(),bytes=src.stat().st_size)
    print(stats)
    (root/'qa/gate3/apng.json').write_text(json.dumps(stats,indent=2))
if __name__=='__main__':run()
