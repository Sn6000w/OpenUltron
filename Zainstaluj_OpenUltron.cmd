@echo off
setlocal
title Instalator OpenUltron PL
cd /d "%~dp0"

echo ========================================================
echo   OpenUltron PL - Instalacja srodowiska Windows
echo ========================================================
echo.

where uv >nul 2>nul
if errorlevel 1 (
  echo [X] Nie znaleziono narzedzia "uv".
  echo     Zainstaluj je poleceniem: winget install astral-sh.uv
  echo     Nastepnie otworz ponownie ten instalator.
  pause
  exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo [X] Nie znaleziono Node.js ^(wymagane 22+^).
  echo     Zainstaluj je poleceniem: winget install OpenJS.NodeJS.LTS
  echo     Nastepnie otworz ponownie ten instalator.
  pause
  exit /b 1
)

echo [1/4] Tworzenie srodowiska Python ^(.venv^) i instalacja zaleznosci...
uv sync --locked --extra desktop --extra voice --extra ultron-desktop --extra browser
if errorlevel 1 (
  echo [X] Instalacja Python nie powiodla sie.
  pause
  exit /b 1
)

echo.
echo [2/4] Instalacja zaleznosci interfejsu HUD ^(npm ci^)...
pushd frontend
call npm.cmd ci
if errorlevel 1 (
  popd
  echo [X] Instalacja frontendu nie powiodla sie.
  pause
  exit /b 1
)

echo.
echo [3/4] Budowanie interfejsu HUD...
call npm.cmd run build
if errorlevel 1 (
  popd
  echo [X] Build frontendu nie powiodl sie.
  pause
  exit /b 1
)
popd

echo.
echo [4/4] Tworzenie skrotow na Pulpicie i w Menu Start...
".venv\Scripts\python.exe" -m ultron.launcher --shortcut --no-start

echo.
echo ========================================================
echo   Gotowe! Aby uruchomic Ultrona, kliknij skrot "Ultron"
echo   na Pulpicie lub plik "Start Ultron.cmd".
echo   Opcjonalnie zainstaluj Ollama: https://ollama.com/download
echo   i pobierz model: ollama pull qwen3.5:9b
echo   oraz szybszy:    ollama pull qwen3.5:4b
echo ========================================================
pause
exit /b 0
