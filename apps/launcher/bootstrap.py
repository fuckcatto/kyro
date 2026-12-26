"""KyroHub local test setup. Requires 64-bit Python on Windows."""
import os,sys,subprocess,hashlib,zipfile,ctypes,traceback
from pathlib import Path

def launch():
    import tkinter as tk
    root=tk.Tk()
    root.title('KyroHub')
    root.configure(bg='#16151a')
    label=tk.Label(root,text='Preparing KyroHub…',font=('Segoe UI',13),bg='#16151a',fg='#cbbaff',padx=38,pady=28)
    label.pack()
    root.update()
    if sys.version_info<(3,10) or sys.maxsize<2**32:
        raise RuntimeError('Install Python 3.11 or 3.12 x64 and retry.')
    exe=Path(sys.argv[0]).resolve()
    dest=base/'versions'/hashlib.sha256(exe.read_bytes()).hexdigest()[:16]
    with zipfile.ZipFile(exe) as z:
        z.extractall(dest)
    env=base/('python%d%d'%sys.version_info[:2])
    python=env/'Scripts'/'pythonw.exe'
    stamp=env/'requirements.txt'
    req=dest/'requirements.txt'
    if not python.exists() or not stamp.exists() or stamp.read_bytes()!=req.read_bytes():
        label.configure(text='Installing KyroHub dependencies…')
        with (base/'setup.log').open('w') as log:
            for args in ([sys.executable,'-I','-m','venv',str(env)],[str(python.with_name('python.exe')),'-I','-m','pip','install','--disable-pip-version-check','-r',str(req)]):
                proc=subprocess.Popen(args,stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
                while proc.poll() is None:
                    root.update()
                    root.after(100)
                if proc.returncode:raise RuntimeError('Setup failed. See '+str(base/'setup.log'))
        stamp.write_bytes(req.read_bytes())
    root.destroy()
    subprocess.run([str(python),str(dest/'app.py')],cwd=dest,check=True)

if __name__=='__main__':
    base=Path(os.environ['LOCALAPPDATA'])/'KyroHub'
    base.mkdir(parents=True,exist_ok=True)
    try:launch()
    except Exception as exc:
        (base/'launcher.log').write_text(traceback.format_exc(),encoding='utf8')
        ctypes.windll.user32.MessageBoxW(None,str(exc),'KyroHub',16)
