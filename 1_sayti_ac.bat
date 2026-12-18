@echo off
rem Sayti bu komputerde acir: http://localhost:5000
cd /d "%~dp0"
title Sayt - bu pencereni baglamayin
start "" cmd /c "timeout /t 5 >nul & start http://localhost:5000"
python web.py
echo.
echo Sayt dayandi. Yuxarida xeta varsa, README.md faylina baxin.
pause
