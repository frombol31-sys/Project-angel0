# GORE ZONE — working notes

## Release deliverables (owner's standing rule)
When a new version is built, deliver ONLY:
- the Android APK (`build/build-apk36.sh`, bump `VERSION_CODE`);
- the Windows installer `GoreZone-Setup.exe` (`build/build-installer.sh`);
- the claude.ai artifact update (`build/make-artifact.py`).

NEVER build or send:
- the web version (`GoreZone-web.zip`);
- the bare `GoreZone.exe` without the installer (it is only an intermediate file of the installer build — do not send it).

## Developer edition
- `GZ_DEV=1` before `build/build-apk36.sh` → `GoreZone-Dev.apk` (package `com.gorezone.game.dev`, label "GORE ZONE Dev", installs next to the normal game).
- `GZ_DEV=1 build/build-installer.sh` → `GoreZone-Dev-Setup.exe` (installs as "GORE ZONE Dev").
- Dev artifact: the normal artifact page with `<script>window.GZ_DEV = 1;</script>` prepended and the title "GORE ZONE Dev". `?dev=1` in the URL also turns the panel on.
- In game: DEV button / F1 / backquote opens the dev panel (cheats, spawning, time speed, stats).

## Version number
- In-game version text comes from `const GZ_VER` in `game/index.html` (menu label, DEV BUILD tag, dev panel). Bump it together with `VERSION_NAME`, `APPVER` in `build/desktop/installer.nsi` and `-PversionName` in `.github/workflows/android.yml`.

## Google Play edition
- `GZ_PLAY=1` (env for `build/make-app-assets.py` / `build/build-apk36.sh`) or `?play=1` in the URL → `const PLAY` in the game: no suicide (emote, X key, `/suicide`, help text), children and teens are knocked down without blood, get up and run (never die, never infected, thrown back by the void, ignored by the corruption). All other gore stays.
- The GitHub workflow `.github/workflows/android.yml` (manual start only) always builds the Play edition AAB + APK, signed with the upload key from the repository secrets. It lives on the work branch, so start it via the API (`actions/workflows/android.yml/dispatches` with the branch as `ref`).
- versionCode of CI builds = 300 + run number; local APKs must use a higher number once a CI build is uploaded to Play.
