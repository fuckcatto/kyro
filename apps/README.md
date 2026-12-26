# KyroHub · Windows desktop test

KyroHub is a native Windows application using its own bundled Qt WebEngine renderer. It does not launch or sign into Microsoft Edge, Chrome or any other installed browser. Python, Qt, artwork and completion-time dependencies are all packaged.

Download the KyroHub-Windows-x64 artifact from the latest successful test-branch Actions run. Extract the entire ZIP to one folder, keep the included runtime files alongside KyroHub.exe, and double-click KyroHub.exe. Do not move the executable out of that folder. No installer, administrator privileges or developer environment is needed. This is an unsigned test build.

Steam detection, local data and settings are preserved in %LOCALAPPDATA%/KyroHub. The only Discord integration is a Join Discord button that opens Kyro's invitation in the default browser on click. There is no Discord authentication, Rich Presence, role check or hosted recap account. The app has five pages: Overview, Library, Achievements, Statistics and Settings. Discovery and the completion list are library filters. Personal ratings and custom artwork are in each game dashboard. No plugin placeholder, hosted sharing, library-value estimate, or background session recorder remains. Existing library/achievement history is retained. Reviews and completion estimates are fetched only for games currently in view and displayed when available.

Check the account and game before editing achievements. Selection clears on filter changes. Changes affect the real profile; some games reject them and unlock dates may be lost. Only use where allowed. Steam library coverage depends on local Steam caches and profile visibility. Online metadata is best effort.

Build on Windows x64 with Python 3.11:
    
    python -m pip install -r requirements.txt "pyinstaller>=6.11,<7"
    python -m unittest discover
    node filters.test.js
    node controls.test.js
    python build.py

The build tests the packaged executable, local API and embedded window using synthetic data. It does not connect to Steam for the test or modify achievements. The portable build includes dynamically linked Qt libraries and their license information. Startup errors are logged to %LOCALAPPDATA%/KyroHub/startup.log.
