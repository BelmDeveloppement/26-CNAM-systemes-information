@echo off
rem Lance le serveur de test puis ouvre la tour de controle dans le navigateur.
start "Serveur de test" powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0serveur.ps1"
timeout /t 3 /nobreak >nul
start "" "http://localhost:8765/tdc-test.html#s=ABC123"
