@echo off
rem Renderer Compatibility (OpenGL 3.3) para equipos modestos: conserva foco y sombras,
rem sin niebla volumetrica ni SSAO.
call "%~dp0JUGAR.bat" --rendering-method gl_compatibility
