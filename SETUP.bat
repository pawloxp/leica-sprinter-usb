@echo off
REM ===================================================================
REM  Leica Sprinter - one-click setup and download
REM  Dolnoslaskie Biuro Geodezyjne (DBG)     https://github.com/pawloxp/leica-sprinter-usb
REM
REM  You can read this file in Notepad. Nothing is hidden. It does:
REM    1. asks the program whether it can reach the instrument
REM    2. if the driver is wrong, installs driver\Sprinter.inf
REM       (this is the only step that asks for administrator rights)
REM    3. starts the program
REM ===================================================================

setlocal
cd /d "%~dp0"

REM Always call by full path: some systems refuse to run programs from the
REM current directory (NoDefaultCurrentDirectoryInExePath).
set "EXE=%~dp0SprinterDownload.exe"
set "INF=%~dp0driver\Sprinter.inf"

REM Re-entry point used for the elevated driver install (see below).
if /I "%~1"=="INSTALLDRIVER" goto INSTALLDRIVER

title Leica Sprinter - setup (DBG)
set TRIED=0

echo.
echo   Leica Sprinter - setup
echo   Dolnoslaskie Biuro Geodezyjne
echo   ------------------------------------------------------------
echo.

if not exist "%EXE%" (
    echo   SprinterDownload.exe is missing.
    echo   Keep this .bat in the same folder as the program.
    echo.
    pause
    exit /b 1
)

:CHECK
echo   Checking the connection...
"%EXE%" --check
set RC=%ERRORLEVEL%
echo.

if "%RC%"=="0" goto RUN
if "%RC%"=="3" goto NEEDDRIVER
if "%RC%"=="2" goto NODEVICE
if "%RC%"=="4" goto NOANSWER
goto FAILED


:NEEDDRIVER
if "%TRIED%"=="1" goto DRIVERFAILED
echo   The instrument is connected but uses the wrong driver.
echo   Installing the WinUSB driver package - Windows will ask for
echo   administrator rights. Please accept.
echo.
set TRIED=1
powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -ArgumentList 'INSTALLDRIVER' -Verb RunAs -Wait"
echo   Re-checking...
echo.
goto CHECK


:INSTALLDRIVER
REM --- runs in a separate, elevated window ---
echo.
echo   Installing WinUSB driver package for the Sprinter...
echo.
pnputil /add-driver "%INF%" /install
echo.
pnputil /scan-devices >nul 2>&1
echo   Done. This window closes in a moment.
timeout /t 4 >nul
exit /b


:RUN
echo   Ready. Starting the program...
echo.
start "" "%EXE%"
exit /b 0


:NODEVICE
echo   No Sprinter found on USB.
echo.
echo   1. Take the battery holder out - the socket is underneath it.
echo   2. Plug the cable into the Sprinter and the computer.
echo   3. Switch the Sprinter ON.
echo   4. Wait for the USB icon on its display and two beeps.
echo.
echo   The most common cause is a powered-down instrument: the Sprinter
echo   switches itself off after 15 minutes idle.
echo.
choice /C TN /N /M "   Try again? [T]ak/yes  [N]ie/no: "
if errorlevel 2 exit /b 2
echo.
goto CHECK


:NOANSWER
echo   The instrument did not answer.
echo.
echo   Close Leica's Sprinter Data Loader if it is running, then unplug
echo   the cable, wait five seconds and plug it back in.
echo.
choice /C TN /N /M "   Try again? [T]ak/yes  [N]ie/no: "
if errorlevel 2 exit /b 4
echo.
goto CHECK


:DRIVERFAILED
echo   The automatic driver installation did not take.
echo.
echo   Do it by hand with Zadig - it takes four clicks:
echo     1. download and run  https://zadig.akeo.ie/
echo     2. Options  ^>  List All Devices
echo     3. pick "Sprinter" in the list, choose WinUSB on the right
echo     4. press Install Driver, then run this file again
echo.
choice /C TN /N /M "   Open the Zadig page now? [T]ak/yes  [N]ie/no: "
if errorlevel 2 exit /b 3
start "" "https://zadig.akeo.ie/"
exit /b 3


:FAILED
echo   Something else went wrong - the message above says what.
echo   If you cannot place it, please open an issue:
echo   https://github.com/pawloxp/leica-sprinter-usb/issues
echo.
pause
exit /b 1
