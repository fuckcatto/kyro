# KyroHub · Windows test
Steam companion for Windows x64. Download KyroHub.exe from this branch. The checked-in launcher needs Python 3.11 or 3.12 x64 with tkinter and the Python launcher. It extracts its bundled source into %LOCALAPPDATA%/KyroHub/versions and installs dependencies into a private virtual environment on first run. Internet access is required. Check setup.log and launcher.log in the KyroHub folder if setup fails. Rebuild this variant on x64 Linux with GCC, GNU binutils and Python via bash launcher/make.sh.

The separate Windows Actions build uses PyInstaller to include Python. When available, extract its KyroHub-Windows-x64 artifact. Start Steam and sign in first. Requires WebView2. Test builds are unsigned.

KyroHub keeps its own data in %LOCALAPPDATA%/KyroHub. The previous Formline installation stays separate. Library coverage depends on local Steam caches and public profile visibility. Online ratings and times are best effort. Discord pairing and hosted recaps depend on the existing Formline service. Plugins are coming soon.

Check the active account and game before confirming achievement edits. Selection persists across filters until cleared or the panel reloads. Changes affect the real profile and timestamps may be lost. Some games reject edits. Refresh to verify. Only use where allowed.

To build from this directory on Windows with 64-bit Python 3.11, run the following in a fresh virtual environment.

    python -m pip install -r requirements.txt "pyinstaller>=6.11,<7"
    python -m unittest discover
    python build.py

The build checks packaged assets via the loopback server without writing to Steam. It does not exercise live Steam, Discord or WebView2 rendering.
