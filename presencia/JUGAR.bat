@echo off
rem Inciso - Prototipo 01: Presencia. Arranca el proyecto con Godot 4.3 (Forward+).
rem Si Godot esta en otra ruta, define INCISO_GODOT_DIR antes de ejecutar este archivo.
setlocal
if "%INCISO_GODOT_DIR%"=="" set "INCISO_GODOT_DIR=C:\Herramientas\Godot43"
set "GODOT=%INCISO_GODOT_DIR%\Godot_v4.3-stable_win64.exe"
set "GODOTC=%INCISO_GODOT_DIR%\Godot_v4.3-stable_win64_console.exe"
if not exist "%GODOT%" (
  echo No encuentro Godot 4.3 en "%INCISO_GODOT_DIR%".
  echo Descargalo de https://godotengine.org/download/archive/4.3-stable/ y extraelo ahi.
  pause & exit /b 1
)
if not exist "%~dp0proyecto\.godot\imported" (
  echo Primera ejecucion: importando recursos ^(1-2 minutos^)...
  "%GODOTC%" --headless --path "%~dp0proyecto" --editor --import
)
start "" "%GODOT%" --path "%~dp0proyecto" %*
