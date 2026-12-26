@echo off
cd /d "%~dp0"
copy /b BossTest.zip.partaa+BossTest.zip.partab BossTest.zip >nul
tar -xf BossTest.zip
if errorlevel 1 (echo Extraction impossible. & pause & exit /b 1)
del BossTest.zip
start "" BossTest.exe
