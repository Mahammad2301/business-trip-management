@echo off
rem Sayta muveqqeti internet unvani verir. Evvel 1_sayti_ac.bat acilmalidir.
title Internet linki - bu pencereni baglamayin
set "CF=%ProgramFiles(x86)%\cloudflared\cloudflared.exe"
if not exist "%CF%" set "CF=cloudflared"
echo https://....trycloudflare.com unvani asagida gorunecek.
echo Acilmasi 5-10 deqiqe ceke biler. Dayandirmaq ucun Ctrl+C.
echo.
"%CF%" tunnel --url http://localhost:5000
pause
