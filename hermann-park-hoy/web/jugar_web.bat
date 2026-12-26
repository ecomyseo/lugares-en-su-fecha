@echo off
chcp 65001 >nul
title Hermann Park hoy
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." -Titulo "Hermann Park, Houston, hoy" %*
if errorlevel 1 pause
