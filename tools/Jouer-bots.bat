@echo off
rem Joueurs automatiques (docs/essai-reseau.md). A placer a cote de BattleRoyale.exe.
chcp 65001 >nul
cd /d "%~dp0"
if not exist BattleRoyale.exe (
	echo BattleRoyale.exe introuvable : placez ce fichier dans le dossier du jeu.
	pause
	exit /b 1
)
rem Au double-clic : deux questions. En argument : Jouer-bots.bat 50 hote:7777 "--parties=2"
set NOMBRE=%~1
set ADRESSE=%~2
if not "%NOMBRE%"=="" goto options
set NOMBRE=8
set /p NOMBRE="Nombre de joueurs automatiques (1 a 64) [8] : "
set /p ADRESSE="Adresse du serveur (Entree = celle du jeu) : "
:options
set OPTIONS=--joueurs-auto=%NOMBRE%
if not "%ADRESSE%"=="" set OPTIONS=%OPTIONS% --adresse=%ADRESSE%
set OPTIONS=%OPTIONS% %~3 %~4 %~5 %~6
set CONSEIL=
if %NOMBRE% GTR 8 set CONSEIL=Plus de 8 : le serveur doit etre lance avec  -- --par-adresse=%NOMBRE%
del bilan-bots.txt 2>nul
>bots-veille.txt echo 1
start "" BattleRoyale.exe --headless -- %OPTIONS% "--bilan=%CD%\bilan-bots.txt" "--veille=%CD%\bots-veille.txt"

:boucle
>bots-veille.txt echo 1
cls
if defined CONSEIL echo %CONSEIL%
if exist bilan-bots.txt (type bilan-bots.txt) else (echo Demarrage...)
findstr /c:"fin=oui" bilan-bots.txt >nul 2>nul && goto fini
echo.
echo Appuyez sur A pour arreter (ou fermez la fenetre : arret en moins d'une minute).
choice /c AC /n /t 10 /d C >nul
if errorlevel 2 goto boucle
del bots-veille.txt
echo Arret en cours...
timeout /t 12 /nobreak >nul
type bilan-bots.txt

:fini
del bots-veille.txt 2>nul
echo.
echo Bilan garde dans bilan-bots.txt
pause
