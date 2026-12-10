@echo off
cd /d "%~dp0"
python -m pip install -r requirements.txt
if errorlevel 1 goto failed
python scripts\prepare_papers.py
if errorlevel 1 goto failed
python scripts\validate.py --kind input --path data\submission\inputs.jsonl
if errorlevel 1 goto failed
echo Papers ready in data\papers
pause
exit /b 0
:failed
echo Preparation failed. See details above.
pause
exit /b 1
