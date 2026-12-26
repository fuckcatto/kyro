"""Window host and optional components for the portable build."""
import importlib.util,importlib,os,sys,threading,subprocess,time,webbrowser
from pathlib import Path
from collections import OrderedDict

packages=OrderedDict([('PIL','Pillow>=11,<13'),('pypresence','pypresence>=4.3,<5'),('howlongtobeatpy','howlongtobeatpy>=1,<2')])
lock=threading.Lock()
status={}
last_seen=time.monotonic()
closed=None

def prepare(home):
    global directory
    directory=home/('components-%d.%d'%sys.version_info[:2])
    if not getattr(sys,'frozen',False):
        for name in packages:
            sys.path.append(str(directory/name))
    for name in packages:
        status[name]='ready' if importlib.util.find_spec(name) else 'pending'

def install(home):
    if getattr(sys,'frozen',False) or not lock.acquire(False):return
    try:
        python=Path(sys.executable).with_name('python.exe')
        for name,package in packages.items():
            if status[name]=='ready':continue
            status[name]='loading'
            try:
                with (home/'components.log').open('a',encoding='utf8') as log:
                    subprocess.run([str(python),'-I','-m','pip','install','--disable-pip-version-check',
                        '--only-binary=:all:','--retries','1','--timeout','10','--upgrade','--target',str(directory/name),package],
                        stdout=log,stderr=subprocess.STDOUT,timeout=120,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
                importlib.invalidate_caches()
                status[name]='ready' if importlib.util.find_spec(name) else 'failed'
            except Exception:status[name]='failed'
    finally:lock.release()

def heartbeat(leaving=False):
    global last_seen,closed
    last_seen=time.monotonic()
    closed=last_seen if leaving else None

def window(url,home,minimized):
    if getattr(sys,'frozen',False):
        import webview
        webview.create_window('KyroHub',url,width=1220,height=780,min_size=(680,520),minimized=minimized)
        webview.start()
        return
    opened=False
    if os.name=='nt':
        for folder in ('ProgramFiles(x86)','ProgramFiles','LOCALAPPDATA'):
            if not os.getenv(folder):continue
            for relative in ('Microsoft/Edge/Application/msedge.exe','Google/Chrome/Application/chrome.exe'):
                browser=Path(os.environ[folder])/relative
                if not browser.is_file():continue
                info=subprocess.STARTUPINFO()
                if minimized:
                    info.dwFlags|=subprocess.STARTF_USESHOWWINDOW
                    info.wShowWindow=2
                try:
                    subprocess.Popen([str(browser),'--app='+url,'--window-size=1220,780','--no-first-run',
                        '--user-data-dir='+str(home/'window')],startupinfo=info)
                    opened=True
                    break
                except OSError:pass
            if opened:break
    if not opened and not webbrowser.open(url):raise RuntimeError('No browser available.')
    heartbeat()
    while True:
        time.sleep(1)
        if closed is not None and time.monotonic()-last_seen>2:return
        if time.monotonic()-last_seen>240:return
