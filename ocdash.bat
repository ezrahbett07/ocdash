@echo off
setlocal
set "OPENCODE_DB=C:\Users\senior\.local\share\opencode\opencode.db"
set "PYTHON=C:\Users\senior\AppData\Local\Programs\Python\Python313\python.exe"
set "SCRIPT=%~dp0ocdash.py"
if not exist "%SCRIPT%" (
    echo ocdash.py not found next to this launcher.
    exit /b 1
)
"%PYTHON%" "%SCRIPT%" %*
