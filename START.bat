@echo off
REM ===================================================================
REM  Leica Sprinter - pobieranie danych
REM  Dolnoslaskie Biuro Geodezyjne (DBG)
REM
REM  Ten plik mozesz otworzyc w Notatniku i przeczytac - nie ma tu
REM  nic ukrytego. Robi dokladnie trzy rzeczy:
REM    1. sprawdza, czy jest zainstalowany Python
REM    2. dokłada dwie biblioteki do obslugi USB (pyusb, libusb-package)
REM    3. uruchamia sprinter_usb.py, ktory jest obok w tym folderze
REM ===================================================================

cd /d "%~dp0"
title Leica Sprinter - pobieranie danych (DBG)

echo.
echo   Leica Sprinter - pobieranie danych
echo   Dolnoslaskie Biuro Geodezyjne
echo   ------------------------------------------------------------
echo.

REM --- 1. Czy jest Python? ------------------------------------------
set PY=
where py >nul 2>&1 && set PY=py
if "%PY%"=="" (
    where python >nul 2>&1 && set PY=python
)

if "%PY%"=="" (
    echo   Nie znaleziono Pythona.
    echo.
    echo   Zainstaluj go raz - to zajmuje minute. Masz dwie mozliwosci:
    echo.
    echo     A^) W wierszu polecen wpisz:   winget install Python.Python.3.13
    echo     B^) Albo pobierz ze strony:    https://www.python.org/downloads/
    echo        WAZNE: zaznacz "Add python.exe to PATH" podczas instalacji.
    echo.
    echo   Potem uruchom ten plik jeszcze raz.
    echo.
    pause
    exit /b 1
)

echo   Python: znaleziony (%PY%^)

REM --- 2. Biblioteki do USB -----------------------------------------
echo   Sprawdzam biblioteki USB...
%PY% -c "import usb.core, libusb_package" >nul 2>&1
if errorlevel 1 (
    echo   Instaluje pyusb i libusb-package...
    %PY% -m pip install --quiet --upgrade pip
    %PY% -m pip install --quiet -r requirements.txt
    if errorlevel 1 (
        echo.
        echo   Instalacja bibliotek nie powiodla sie.
        echo   Sprawdz polaczenie z internetem i sprobuj ponownie.
        echo.
        pause
        exit /b 1
    )
    echo   Gotowe.
) else (
    echo   Biblioteki: sa juz zainstalowane
)

REM --- 3. Uruchomienie ----------------------------------------------
echo.
%PY% sprinter_usb.py
