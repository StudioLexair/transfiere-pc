@echo off
title TransfierePC - Tu nube local
cd /d %~dp0
echo Arrancando TransfierePC...
python server.py
if errorlevel 1 (
  echo.
  echo No se pudo arrancar. Asegurate de tener Python 3 instalado:
  echo https://www.python.org/downloads/
  echo En el instalador marca "Add Python to PATH".
  pause
)
