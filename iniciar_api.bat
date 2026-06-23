@echo off
title API GENIOS - Datasul
echo ============================================================
echo   API GENIOS ^→ Datasul  v1.0.0
echo ============================================================
echo.

cd /d "%~dp0"

REM Verifica se Python está disponível
python --version >nul 2>&1
if errorlevel 1 (
    echo ERRO: Python nao encontrado. Instale Python 3.x e adicione ao PATH.
    pause
    exit /b 1
)

REM Instala dependências se necessário
echo Verificando dependencias...
pip install -r requirements.txt --quiet

echo.
echo Iniciando servidor na porta 5000...
echo Acesse: http://localhost:5000/health
echo Pressione Ctrl+C para encerrar.
echo.

python app.py --host 0.0.0.0 --port 5000

pause
