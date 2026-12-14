; Запускалка «Зацепер.exe»: открывает игру отдельным окном (Edge в режиме приложения),
; если Edge нет — в браузере по умолчанию.
Unicode true
!include "WordFunc.nsh"
Name "Зацепер"
OutFile "${OUTDIR}\Zaceper.exe"
Icon "..\icon\zaceper.ico"
SilentInstall silent
RequestExecutionLevel user
VIProductVersion "1.0.0.0"
VIAddVersionKey "ProductName" "Зацепер"
VIAddVersionKey "FileDescription" "Зацепер — симулятор"
VIAddVersionKey "FileVersion" "1.0"

Section
  StrCpy $0 "$EXEDIR\game\index.html"
  IfFileExists $0 +3
    MessageBox MB_ICONSTOP "Файлы игры не найдены. Переустанови «Зацепер»."
    Quit
  ${WordReplace} $0 "\" "/" "+" $1
  ${WordReplace} $1 " " "%20" "+" $1
  StrCpy $1 "file:///$1"
  ; ищем Microsoft Edge
  ReadRegStr $2 HKLM "SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe" ""
  IfFileExists $2 found
  ReadRegStr $2 HKCU "SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\msedge.exe" ""
  IfFileExists $2 found
  StrCpy $2 "$PROGRAMFILES32\Microsoft\Edge\Application\msedge.exe"
  IfFileExists $2 found
  StrCpy $2 "$PROGRAMFILES64\Microsoft\Edge\Application\msedge.exe"
  IfFileExists $2 found
  ExecShell "open" "$0"
  Quit
  found:
  Exec '"$2" --app="$1" --user-data-dir="$LOCALAPPDATA\Zaceper\profile" --window-size=1280,760 --no-first-run --no-default-browser-check --autoplay-policy=no-user-gesture-required --ignore-gpu-blocklist'
SectionEnd
