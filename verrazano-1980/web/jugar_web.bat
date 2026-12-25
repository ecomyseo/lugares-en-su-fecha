@echo off
chcp 65001 >nul
title Brooklyn 1980 - Parque John Paul Jones
where node >nul 2>nul || (echo No encuentro Node.js, que hace falta para el servidor del juego. & pause & exit /b 1)
set "CHROME=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not exist "%CHROME%" set "CHROME=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if exist "%CHROME%" (start "" "%CHROME%" --new-window http://127.0.0.1:8125/) else echo No encuentro Google Chrome: copia la dirección en tu navegador.
echo.
echo   Parque John Paul Jones, Brooklyn, 27 de octubre de 1980
echo   Dirección: http://127.0.0.1:8125/
echo.
echo   Deja esta ventana abierta mientras juegas. Al cerrarla se para el servidor.
node "%~dp0..\..\motor-web\servidor.mjs" "%~dp0." 8125
if errorlevel 1 (echo El servidor no ha arrancado: puede que el puerto 8125 esté ocupado. & pause)
