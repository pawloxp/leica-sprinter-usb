@echo off
REM ===================================================================
REM  Buduje samodzielny plik SprinterDownload.exe ze zrodla obok.
REM
REM  Dzieki temu mozesz sam sprawdzic, ze opublikowana binarka powstaje
REM  z tego samego kodu, ktory widzisz w repozytorium - nie musisz nam
REM  wierzyc na slowo.
REM
REM  Wymaga: Python 3.9+ oraz internetu (do pobrania zaleznosci).
REM  Wynik znajdziesz w:  dist\SprinterDownload.exe
REM ===================================================================

cd /d "%~dp0"
title Budowanie SprinterDownload.exe

set PY=
where py >nul 2>&1 && set PY=py
if "%PY%"=="" where python >nul 2>&1 && set PY=python
if "%PY%"=="" (
    echo   Brak Pythona. Zainstaluj go i sprobuj ponownie.
    pause & exit /b 1
)

echo   Instaluje zaleznosci budowania...
%PY% -m pip install --quiet -r requirements.txt pyinstaller
if errorlevel 1 ( echo   Nie udalo sie zainstalowac zaleznosci. & pause & exit /b 1 )

echo   Buduje...
%PY% -m PyInstaller ^
    --onefile ^
    --console ^
    --name SprinterDownload ^
    --icon assets\logo_dbg.ico ^
    --collect-all libusb_package ^
    --noconfirm ^
    sprinter_usb.py

if errorlevel 1 ( echo   Budowanie nie powiodlo sie. & pause & exit /b 1 )

echo.
echo   Gotowe: dist\SprinterDownload.exe
echo.
echo   Suma kontrolna SHA-256 (porownaj z ta podana przy wydaniu na GitHubie):
certutil -hashfile dist\SprinterDownload.exe SHA256 | findstr /v "hash CertUtil"
echo.
pause
