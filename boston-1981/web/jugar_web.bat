@echo off
chcp 65001 >nul
title Boston 1981
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." -Titulo "Boston, North End, sábado 4 de julio de 1981" %*
if errorlevel 1 pause
