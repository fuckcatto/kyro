# KyroHub · Windows test
Steam companion for Windows x64. Download KyroHub.exe from this branch. The portable build uses 64-bit Python 3.10 or newer with py.exe or python.exe available. It opens the local interface in an Edge or Chrome app window, with your default browser as fallback. No installer or administrator rights are required. The launcher unpacks the application into %LOCALAPPDATA%/KyroHub/versions. Keep Steam open and signed in.

With automatic sync enabled, optional packages for artwork editing, completion times and Discord presence download independently in the background using pip. Check Settings → Optional features for status and retries. Logs are under %LOCALAPPDATA%/KyroHub (startup.log, launcher.log and components.log). Rebuild the portable variant on x64 Linux with GCC, GNU binutils and Python via bash launcher/make.sh.

The separate Windows Actions build uses PyInstaller to include Python. When available, extract its KyroHub-Windows-x64 artifact. Start Steam and sign in first. Requires WebView2. Test builds are unsigned.

KyroHub keeps its own data in %LOCALAPPDATA%/KyroHub. The previous Formline installation stays separate. Library coverage depends on local Steam caches and public profile visibility. Online ratings and times are best effort. Discord pairing and hosted recaps depend on the existing Formline service. Plugins are coming soon.

Check the active account and game before confirming achievement edits. Changing an achievement filter clears the current selection. Changes affect the real profile and timestamps may be lost. Some games reject edits. Refresh to verify. Only use where allowed.

To build from this directory on Windows with 64-bit Python 3.11, run the following in a fresh virtual environment.

    python -m pip install -r requirements.txt "pyinstaller>=6.11,<7"
    python -m unittest discover
    python build.py

The build checks packaged assets via the loopback server without writing to Steam. It does not exercise live Steam, Discord or WebView2 rendering.
