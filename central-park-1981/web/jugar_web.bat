@echo off
chcp 65001 >nul
title Central Park 1981
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." %*
if errorlevel 1 pause
