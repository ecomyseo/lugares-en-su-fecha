@echo off
chcp 65001 >nul
title Hermann Park 1981
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." -Titulo "Hermann Park, Houston, sábado 17 de octubre de 1981" %*
if errorlevel 1 pause
