"""Per-user portable launcher. No package manager or GUI toolkit on the startup path."""
import os,sys,subprocess,hashlib,zipfile,ctypes,traceback,tempfile
from pathlib import Path

def unpack(exe,base):
    dest=base/'versions'/hashlib.sha256(exe.read_bytes()).hexdigest()[:16]
    dest.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(exe) as archive:
        for name in archive.namelist():
            if name=='__main__.py':continue
            if Path(name).name!=name:raise ValueError('Invalid archive')
            target=dest/name
            data=archive.read(name)
            if target.is_file() and target.read_bytes()==data:continue
            with tempfile.NamedTemporaryFile(dir=dest,delete=False) as f:f.write(data)
            Path(f.name).replace(target)
    return dest

def launch(base):
    if sys.version_info<(3,10) or sys.maxsize<2**32:
        raise RuntimeError('KyroHub needs 64-bit Python 3.10 or newer.')
    dest=unpack(Path(sys.argv[0]).resolve(),base)
    python=Path(sys.executable).with_name('pythonw.exe')
    if not python.exists():python=Path(sys.executable)
    with (base/'startup.log').open('a',encoding='utf8') as log:
        subprocess.run([str(python),'-E','-s',str(dest/'app.py')],cwd=dest,check=True,
                       stdout=log,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)

if __name__=='__main__':
    try:
        home=Path(os.environ['LOCALAPPDATA'])/'KyroHub'
        home.mkdir(parents=True,exist_ok=True)
        launch(home)
    except Exception as exc:
        message=str(exc)
        try:
            (home/'launcher.log').write_text(traceback.format_exc(),encoding='utf8')
            message+='\n\nLogs: '+str(home)
        except Exception:pass
        ctypes.windll.user32.MessageBoxW(None,message,'KyroHub could not open',16)
