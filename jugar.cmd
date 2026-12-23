@echo off
rem Abre la linea A en Open Rails, con horario (F10: proximas estaciones). Uso: jugar.cmd [recorrido] [formacion]
rem Recorridos: PlazaDeMayo_SanPedrito (por defecto), SanPedrito_PlazaDeMayo o IdaYVuelta.
rem Si se indica una formacion, se abre sin horario y F10 queda vacio.
set RECORRIDO=%~1
if "%RECORRIDO%"=="" set RECORRIDO=PlazaDeMayo_SanPedrito
set RUTA=%~dp0build\ROUTES\SBA_LINEA_A
if not defined OPENRAILS_DIR set OPENRAILS_DIR=C:\Program Files\Open Rails
if not exist "%OPENRAILS_DIR%\RunActivity.exe" (
  echo No se encuentra Open Rails en "%OPENRAILS_DIR%". Se baja gratis de https://openrails.org
  pause
  exit /b 1
)
if not exist "%RUTA%" (
  echo Falta construir la ruta. Ver CONTRIBUTING.md
  pause
  exit /b 1
)
set OR="%OPENRAILS_DIR%\RunActivity.exe"
if "%~2"=="" (
  start "" %OR% /start /activity "%RUTA%\ACTIVITIES\%RECORRIDO%.act"
) else (
  start "" %OR% /start /explorer "%RUTA%\PATHS\%RECORRIDO%.pat" "%~dp0build\TRAINS\CONSISTS\%~2.con" 12:00 1 0
)
