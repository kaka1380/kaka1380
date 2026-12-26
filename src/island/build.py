"""Local command for the two delivery tracks. No network, repository or publishing operations."""
import os,sys,argparse,shutil,subprocess
from pathlib import Path
from calendar_data import root
here=Path(__file__).resolve().parent
def run():
    ap=argparse.ArgumentParser(description='RMvdesi marble skyline')
    ap.add_argument('--blender',default=os.environ.get('BLENDER_EXE') or shutil.which('blender') or r'C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe')
    ap.add_argument('--cinema',action='store_true',help='24 OptiX frames per theme and true-color APNG')
    ap.add_argument('--cpu',action='store_true',help='4-thread isolated CPU proof in work/cpu')
    ap.add_argument('--exact-local',action='store_true',help='use the original scikit-image quarry for the approved local version')
    ap.add_argument('--encode-only',action='store_true',help='encode the existing OptiX sequences')
    cfg=ap.parse_args()
    if cfg.cpu and (cfg.cinema or cfg.exact_local or cfg.encode_only):ap.error('CPU proof requires the lightweight pipeline')
    mode='cpu' if cfg.cpu else 'island'
    work=root/'work'/mode
    cache=work/'cache'
    cache.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,SKY_RUN=mode,SKY_EXACT_LOCAL='1' if cfg.exact_local else '0',
             SKY_OUT='work/cpu/assets' if cfg.cpu else 'assets',PYTHONDONTWRITEBYTECODE='1')
    for k in ('TMP','TEMP','TMPDIR','BLENDER_USER_RESOURCES','CUDA_CACHE_PATH','OPTIX_CACHE_PATH'):env[k]=str(cache)
    env.update(BLENDER_USER_CONFIG=str(cache/'config'),BLENDER_USER_DATAFILES=str(cache/'datafiles'))
    def py(name,*args):
        subprocess.run([sys.executable,'-B',here/name,*args],cwd=root,env=env,check=True)
    def render(*args):
        subprocess.run([cfg.blender,'-b','--factory-startup',*(['-t','4'] if cfg.cpu else []),
            '--python-exit-code','1','--python',here/'skyline.py','--',*args],cwd=root,env=env,check=True)
    if not cfg.encode_only:
        py('carve.py')
        if cfg.cpu:
            render('1440','20','--cpu','--procedural')
            py('compose.py','1440')
            return
        render('1920','96')
        py('compose.py','1920')
        py('sync.py','validate')
        if cfg.cinema:render('1280','32','--cinema')
    if cfg.cinema or cfg.encode_only:
        py('film.py')
        py('slowcheck.py')
if __name__=='__main__':run()
