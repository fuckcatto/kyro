# KyroHub · Windows test
Steam companion for Windows x64. Download the zipped KyroHub-Windows-x64 artifact from the Actions run and extract KyroHub.exe. Start Steam and sign in first. Requires WebView2. Test builds are unsigned.

KyroHub keeps its own data in %LOCALAPPDATA%/KyroHub. The previous Formline installation stays separate. Library coverage depends on local Steam caches and public profile visibility. Online ratings and times are best effort. Discord pairing and hosted recaps depend on the existing Formline service. Plugins are coming soon.

Check the active account and game before confirming achievement edits. Selection persists across filters until cleared or the panel reloads. Changes affect the real profile and timestamps may be lost. Some games reject edits. Refresh to verify. Only use where allowed.

To build from this directory on Windows with 64-bit Python 3.11, run the following in a fresh virtual environment.

    python -m pip install -r requirements.txt "pyinstaller>=6.11,<7"
    python -m unittest discover
    python build.py

The build checks packaged assets via the loopback server without writing to Steam. It does not exercise live Steam, Discord or WebView2 rendering.
