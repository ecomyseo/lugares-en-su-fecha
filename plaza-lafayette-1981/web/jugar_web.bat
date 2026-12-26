@echo off
chcp 65001 >nul
title Lafayette Square 1981
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." -Titulo "Lafayette Square, Nueva Orleans, sábado 17 de octubre de 1981" %*
if errorlevel 1 pause
