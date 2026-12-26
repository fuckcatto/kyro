"""KyroHub's native desktop window, with its own bundled Qt rendering engine."""
import importlib.util
import os
import sys
from pathlib import Path

status={}
PACKAGES={'PIL':'Artwork editing','howlongtobeatpy':'Completion time estimates'}

def prepare(home):
    for name in PACKAGES:
        status[name]='ready' if importlib.util.find_spec(name) else 'failed'

def window(url,home,minimized=False,*,smoke=False,icon=None):
    from PySide6.QtCore import QTimer,QUrl,Qt
    from PySide6.QtGui import QIcon,QColor
    from PySide6.QtWidgets import QApplication,QMainWindow,QFileDialog,QMessageBox
    from PySide6.QtWebEngineCore import QWebEnginePage,QWebEngineProfile,QWebEngineSettings
    from PySide6.QtWebEngineWidgets import QWebEngineView

    app=QApplication(['KyroHub'])
    app.setApplicationName('KyroHub')
    app.setOrganizationName('Kyro')
    if icon and Path(icon).exists():app.setWindowIcon(QIcon(str(icon)))
    frame=QMainWindow()
    frame.setWindowTitle('KyroHub')
    frame.resize(1220,780)
    frame.setMinimumSize(680,520)
    frame.setStyleSheet('QMainWindow{background:#0b0b0c}')
    root=QUrl(url)

    # The profile has no storage name, so it is off the record and cannot
    # share a Microsoft/Chrome browser profile or trigger their account setup.
    profile=QWebEngineProfile(frame)
    settings=profile.settings()
    for attribute in ('JavascriptCanOpenWindows','LocalContentCanAccessRemoteUrls','LocalContentCanAccessFileUrls','PluginsEnabled'):
        settings.setAttribute(getattr(QWebEngineSettings.WebAttribute,attribute),False)
    class Page(QWebEnginePage):
        def acceptNavigationRequest(self,destination,kind,isMainFrame):
            return (destination.scheme(),destination.host(),destination.port())==(root.scheme(),root.host(),root.port())
        def createWindow(self,_kind):
            return None

    view=QWebEngineView(frame)
    page=Page(profile,view)
    page.setBackgroundColor(QColor('#0b0b0c'))
    view.setPage(page)
    frame.setCentralWidget(view)
    view.setContextMenuPolicy(Qt.ContextMenuPolicy.NoContextMenu)

    def download(request):
        path,_=QFileDialog.getSaveFileName(frame,'Save export',str(Path.home()/'Downloads'/Path(request.downloadFileName()).name))
        if not path:
            request.cancel()
            return
        target=Path(path)
        request.setDownloadDirectory(str(target.parent))
        request.setDownloadFileName(target.name)
        request.accept()
    profile.downloadRequested.connect(download)

    check={'ok':False,'reason':'Window did not finish loading'}
    if smoke:
        stage={'index':0,'busy':False}
        probes=[
            ("document.querySelector('#heading')?.textContent === 'Overview' && document.querySelector('#account')?.textContent === 'Join Discord ↗' && document.querySelector('.brand-mark')?.naturalWidth > 0 && document.querySelectorAll('nav button').length === 5 && state.games.length === 4",'window-preview.png',None),
            ("document.querySelector('#heading')?.textContent === 'Library' && document.querySelectorAll('.game-card').length === 4 && !!document.querySelector('input[type=search]')",'library-preview.png',None),
            ("document.querySelector('#heading')?.textContent === 'Portal 2' && !!document.querySelector('.achievement-section') && document.body.innerText.includes('Unlock all')",'game-preview.png',(700,680)),
            ("innerWidth <= 740 && document.querySelector('main').scrollWidth <= document.querySelector('main').clientWidth + 1 && document.body.innerText.includes('Unlock all')",'compact-preview.png',None),
        ]
        def inspect():
            if stage['busy'] or stage['index']>=len(probes):return
            stage['busy']=True
            page.runJavaScript(probes[stage['index']][0],checked)
        def checked(result):
            stage['busy']=False
            if not result:return
            index=stage['index']
            frame.grab().save(str(home/probes[index][1]))
            stage['index']+=1
            if index==0:page.runJavaScript("nav('library')")
            elif index==1:page.runJavaScript("selected='620'; achievementStatus.set('620',{ready:true}); nav('game')")
            elif index==2:frame.resize(*probes[index][2])
            else:
                check['ok']=True
                check['reason']=''
                frame.close()
        timer=QTimer(frame)
        timer.timeout.connect(inspect)
        timer.start(600)
        QTimer.singleShot(40000,frame.close)
    else:
        def loaded(ok):
            if not ok:QMessageBox.warning(frame,'KyroHub','The local interface did not load. Reopen KyroHub to retry.')
        view.loadFinished.connect(loaded)

    view.load(root)
    frame.showMinimized() if minimized else frame.show()
    if sys.platform=='win32':
        # Match the native system title bar to the dark application.
        try:
            import ctypes
            flag=ctypes.c_int(1)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(frame.winId())),20,ctypes.byref(flag),ctypes.sizeof(flag))
        except Exception:pass
    result=app.exec()
    view.setPage(QWebEnginePage(view))
    page.deleteLater()
    profile.deleteLater()
    if smoke and not check['ok']:raise RuntimeError(check['reason'])
    if result:raise RuntimeError('Desktop window exited with code '+str(result))
