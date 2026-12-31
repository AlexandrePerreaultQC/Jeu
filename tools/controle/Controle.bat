@echo off
rem Contrôle du jeu avant livraison. A garder dans C:\Dev\jeu. Sans argument : la dernière version.
set BANC=%~dp0banc-mesure
set GODOT=%BANC%\godot\Godot_v4.8-stable_win64_console.exe
git -C "%BANC%\Jeu" fetch --quiet origin
git -C "%BANC%\Jeu" checkout --quiet --force --detach origin/claude/project-thread-1x8vre
"%GODOT%" --headless --path "%BANC%\Jeu" -s tools/controle/controle.gd -- --dossier="%BANC%\controle" --version=%1
pause
