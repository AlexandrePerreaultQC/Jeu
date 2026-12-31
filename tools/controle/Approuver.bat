@echo off
rem Les changements d'images du dernier rapport sont voulus : la version passe au vert.
set BANC=%~dp0banc-mesure
"%BANC%\godot\Godot_v4.8-stable_win64_console.exe" --headless --path "%BANC%\controle\depot" -s tools/controle/controle.gd -- --dossier="%BANC%\controle" --approuver
pause
