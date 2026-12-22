@echo off
title TransfierePC - Transferencia directa PC movil
cd /d %~dp0
echo Arrancando TransfierePC (servidor + tunel directo)...
python lanzar.py %*
if errorlevel 1 (
  echo.
  echo No se pudo arrancar. Asegurate de tener Python 3 instalado:
  echo https://www.python.org/downloads/
  echo En el instalador marca "Add Python to PATH".
  pause
)
