@echo off
chcp 65001 >nul
title San Francisco 1980
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0..\..\motor-web\src\mandos\lanzar.ps1" -Web "%~dp0." -Titulo "San Francisco, California Street, sábado 6 de septiembre de 1980" %*
if errorlevel 1 pause
