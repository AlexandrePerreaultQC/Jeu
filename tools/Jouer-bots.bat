@echo off
rem Joueurs automatiques (docs/essai-reseau.md). A placer a cote de BattleRoyale.exe.
chcp 65001 >nul
cd /d "%~dp0"
if not exist BattleRoyale.exe (
	echo BattleRoyale.exe introuvable : placez ce fichier dans le dossier du jeu.
	pause
	exit /b 1
)
rem Au-dela de PAR_PROCESSUS joueurs, le jeu est lance plusieurs fois (un coeur chacun).
set PAR_PROCESSUS=50
rem Au double-clic : deux questions. En argument : Jouer-bots.bat 50 hote:7777 "--parties=2"
set NOMBRE=%~1
set ADRESSE=%~2
if not "%NOMBRE%"=="" goto options
set NOMBRE=8
set /p NOMBRE="Nombre de joueurs automatiques [8] : "
set /p ADRESSE="Adresse du serveur (Entree = celle du jeu) : "
:options
if %NOMBRE% LSS 1 set NOMBRE=8
set OPTIONS=
if not "%ADRESSE%"=="" set OPTIONS=--adresse=%ADRESSE%
set EXTRA=%~3 %~4 %~5 %~6
set CONSEIL=
if %NOMBRE% GTR 8 set CONSEIL=Plus de 8 : le serveur doit etre lance avec  -- --par-adresse=%NOMBRE%
if %NOMBRE% GTR 64 set CONSEIL=Plus de 64 : le serveur refuse au-dela de 64 par PC. Lancez ce fichier sur plusieurs PC.
set /a PROCESSUS=(%NOMBRE% + %PAR_PROCESSUS% - 1) / %PAR_PROCESSUS%
del bilan-bots*.txt 2>nul
>bots-veille.txt echo 1
set RESTE=%NOMBRE%
for /l %%k in (1,1,%PROCESSUS%) do call :lancer %%k

:boucle
>bots-veille.txt echo 1
cls
if defined CONSEIL echo %CONSEIL%
set FINIS=0
for /l %%k in (1,1,%PROCESSUS%) do call :montrer %%k
if %FINIS% GEQ %PROCESSUS% goto fini
echo.
echo Appuyez sur A pour arreter (ou fermez la fenetre : arret en moins d'une minute).
choice /c AC /n /t 10 /d C >nul
if errorlevel 2 goto boucle
del bots-veille.txt
echo Arret en cours...
timeout /t 12 /nobreak >nul
for /l %%k in (1,1,%PROCESSUS%) do call :montrer %%k

:fini
del bots-veille.txt 2>nul
echo.
echo Bilans gardes dans les fichiers bilan-bots*.txt
pause
exit /b 0

rem %1 : numero du processus. Seul, il ecrit bilan-bots.txt comme avant.
:lancer
set /a PART=%RESTE%
if %PART% GTR %PAR_PROCESSUS% set PART=%PAR_PROCESSUS%
set /a RESTE=%RESTE% - %PART%
set BILAN=bilan-bots.txt
if %PROCESSUS% GTR 1 set BILAN=bilan-bots-%1.txt
start "" BattleRoyale.exe --headless -- --joueurs-auto=%PART% %OPTIONS% %EXTRA% "--bilan=%CD%\%BILAN%" "--veille=%CD%\bots-veille.txt"
exit /b 0

:montrer
set BILAN=bilan-bots.txt
if %PROCESSUS% GTR 1 set BILAN=bilan-bots-%1.txt
if not exist %BILAN% (
	echo Demarrage...
	exit /b 0
)
type %BILAN%
findstr /c:"fin=oui" %BILAN% >nul 2>nul && set /a FINIS+=1
exit /b 0
