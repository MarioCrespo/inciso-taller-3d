@echo off
rem Inciso - Silla tipografica: demostracion navegable (Godot 4.3, Forward+).
rem Opciones: JUGAR_TIPOGRAFICO.bat compat   -> renderer Compatibility (OpenGL)
rem           JUGAR_TIPOGRAFICO.bat ventana  -> ventana 1280x720
set GODOT=C:\Herramientas\Godot43\Godot_v4.3-stable_win64.exe
if not exist "%GODOT%" (
  echo No se encuentra Godot 4.3 en %GODOT%
  echo Edita la variable GODOT de este archivo con la ruta de tu Godot_v4.3-stable_win64.exe
  pause
  exit /b 1
)
set PROY=%~dp0.
set EXTRA=
set ARGS=
if /i "%1"=="compat" set EXTRA=--rendering-method gl_compatibility
if /i "%1"=="ventana" set ARGS=-- --ventana
if /i "%2"=="ventana" set ARGS=-- --ventana
if not exist "%PROY%\.godot\imported" (
  echo Primera ejecucion: importando recursos...
  "%GODOT%" --headless --path "%PROY%" --import
)
start "" "%GODOT%" --path "%PROY%" %EXTRA% %ARGS%
