@echo off
rem Abre una linea en Open Rails, con horario (F10: proximas estaciones). Uso: jugar.cmd [recorrido] [formacion]
rem Linea A: PlazaDeMayo_SanPedrito (por defecto), SanPedrito_PlazaDeMayo o IdaYVuelta.
rem Linea C: Retiro_Constitucion, Constitucion_Retiro o IdaYVueltaC.
rem Si se indica una formacion, se abre sin horario y F10 queda vacio.
set RECORRIDO=%~1
if "%RECORRIDO%"=="" set RECORRIDO=PlazaDeMayo_SanPedrito
set RUTA=
for %%L in (A C) do if exist "%~dp0build\ROUTES\SBA_LINEA_%%L\PATHS\%RECORRIDO%.pat" set RUTA=%~dp0build\ROUTES\SBA_LINEA_%%L
if not defined OPENRAILS_DIR set OPENRAILS_DIR=C:\Program Files\Open Rails
if not exist "%OPENRAILS_DIR%\RunActivity.exe" (
  echo No se encuentra Open Rails en "%OPENRAILS_DIR%". Se baja gratis de https://openrails.org
  pause
  exit /b 1
)
if not defined RUTA (
  echo No existe el recorrido %RECORRIDO%, o falta construir su linea. Ver CONTRIBUTING.md
  pause
  exit /b 1
)
set OR="%OPENRAILS_DIR%\RunActivity.exe"
if "%~2"=="" (
  start "" %OR% /start /activity "%RUTA%\ACTIVITIES\%RECORRIDO%.act"
) else (
  start "" %OR% /start /explorer "%RUTA%\PATHS\%RECORRIDO%.pat" "%~dp0build\TRAINS\CONSISTS\%~2.con" 12:00 1 0
)
