from pathlib import Path
import sys,zipfile,shutil
out=Path('../KyroHub.exe')
shutil.copyfile(sys.argv[1],out)
with zipfile.ZipFile(out,'a',zipfile.ZIP_DEFLATED) as z:
    z.write('bootstrap.py','__main__.py')
    for name in 'app.py desktop.py steam.py local_library.py extensions.py community.py automation.py native_achievements.py auth_broker.py steam-config.json requirements.txt index.html app.js extra.js formline.css steam.css formline.svg'.split():
        z.write('../'+name,name)
