@echo off
rem Inciso - Taller identico al boceto 04 (el bicho solo se oye) (Godot 4.3, Forward+).
rem Opcion: JUGAR_TALLER.bat ventana  -> ventana 1280x720
set GODOT=C:\Herramientas\Godot43\Godot_v4.3-stable_win64.exe
if not exist "%GODOT%" (
  echo No se encuentra Godot 4.3 en %GODOT%
  pause
  exit /b 1
)
set PROY=%~dp0.
set ARGS=
if /i "%1"=="ventana" set ARGS=-- --ventana
if not exist "%PROY%\.godot\imported" "%GODOT%" --headless --path "%PROY%" --import
start "" "%GODOT%" --path "%PROY%" res://scenes/taller_boceto.tscn %ARGS%
