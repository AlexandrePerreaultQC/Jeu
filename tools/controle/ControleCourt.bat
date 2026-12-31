@echo off
rem Contrôle court pendant le travail : bogues signalés, photos, fluidité. N'autorise pas à publier.
call "%~dp0Controle.bat" "%~1" --court
