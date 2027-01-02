@echo off
rem Contrôle du jeu avant livraison. A garder dans C:\Dev\jeu. Sans argument : la dernière version.
set BANC=%~dp0banc-mesure
set DEPOT=%BANC%\controle\depot
set GODOT=%BANC%\godot\Godot_v4.8-stable_win64_console.exe
if not exist "%DEPOT%\project.godot" git clone -c core.autocrlf=false https://github.com/AlexandrePerreaultQC/Jeu.git "%DEPOT%"
git -C "%DEPOT%" fetch --quiet origin
git -C "%DEPOT%" checkout --quiet --force --detach origin/claude/project-thread-1x8vre
if not exist "%DEPOT%\tools\controle\controle.gd" git -C "%DEPOT%" checkout --quiet --force --detach origin/claude/project-thread-em7wus
"%GODOT%" --headless --path "%DEPOT%" --import > "%BANC%\controle\depot-import.txt" 2>&1
"%GODOT%" --headless --path "%DEPOT%" -s tools/controle/controle.gd -- --dossier="%BANC%\controle" --version=%~1 %2
pause
