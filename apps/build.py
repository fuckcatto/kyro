"""Build a self-contained Windows application. Run only on an x64 Windows host."""
import sys, subprocess, os, tempfile, shutil, importlib.metadata
from pathlib import Path
from PIL import Image
os.chdir(Path(__file__).resolve().parent)
if sys.platform!='win32' or sys.maxsize<2**32:
    raise SystemExit('Build on 64-bit Windows.')
# Preserve the supplied logo exactly; convert to the Windows icon container.
with Image.open('kyro-logo.webp') as logo:
    logo.convert('RGBA').resize((256,256),Image.Resampling.LANCZOS).save('kyro.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
# A portable folder keeps dynamic libraries accessible and avoids unpacking
# the large Qt engine on every launch. The artifact contains the executable
# and all required libraries, including Python.
args=[sys.executable,'-m','PyInstaller','--noconfirm','--onedir','--windowed','--name','KyroHub','--icon','kyro.ico']
for f in ('index.html','steam.css','app.js','extra.js','kyro-logo.webp','kyro.ico'):
    args+=['--add-data',f+';.']
subprocess.run(args+['--collect-all','howlongtobeatpy','app.py'],check=True)
folder=Path('dist/KyroHub').resolve()
exe=folder/'KyroHub.exe'
env={**os.environ,'QTWEBENGINE_CHROMIUM_FLAGS':'--disable-gpu'}
with tempfile.TemporaryDirectory() as tmp:
    env['LOCALAPPDATA']=tmp
    for flag,marker in [('--self-test','passed'),('--window-test','window-passed')]:
        subprocess.run([str(exe),flag],env=env,timeout=90,check=True)
        assert (Path(tmp)/'KyroHub'/marker).is_file(),flag+' did not complete'
    for preview in ('window-preview.png','library-preview.png','game-preview.png','compact-preview.png'):
        shutil.copy2(Path(tmp)/'KyroHub'/preview,Path('dist')/preview)
licenses=folder/'licenses';licenses.mkdir(exist_ok=True)
for name in ('PySide6','PySide6_Essentials','PySide6_Addons','shiboken6','Pillow','howlongtobeatpy'):
    dist=importlib.metadata.distribution(name)
    for entry in dist.files or []:
        if 'license' in str(entry).lower() and '.dist-info' in str(entry) and entry.locate().is_file():
            shutil.copy2(entry.locate(),licenses/(name+'-'+entry.name))
print('Windows executable and embedded desktop window verified.')
