import sys, subprocess, os, tempfile
from pathlib import Path
from PIL import Image, ImageDraw
os.chdir(Path(__file__).resolve().parent)
im=Image.new('RGBA',(256,256))
d=ImageDraw.Draw(im)
d.rounded_rectangle((0,0,255,255),55,'#18171d')
d.line([(70,51),(70,205)],'#cbbaff',27)
d.line([(190,52),(98,128),(190,204)],'#cbbaff',27)
im.save('kyro.ico')
args=[sys.executable,'-m','PyInstaller','--noconfirm','--onefile','--windowed','--name','KyroHub','--icon','kyro.ico']
for f in ('index.html','formline.css','steam.css','app.js','extra.js','steam-config.json','formline.svg'):
    args+=['--add-data',f+';.']
subprocess.run(args+['--hidden-import','pypresence','--collect-all','webview','--collect-all','howlongtobeatpy','app.py'],check=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run(['dist/KyroHub.exe','--self-test'],env={**os.environ,'LOCALAPPDATA':tmp},timeout=60,check=True)
    assert (Path(tmp)/'KyroHub'/'passed').exists()
