@echo off
cd /d "%~dp0"

rem --- Python ---
set PY=python
where py >nul 2>nul && set PY=py
%PY% --version >nul 2>nul || (echo Python not found. Install it from python.org and tick "Add to PATH". & pause & exit /b)

rem --- Virtual env + libraries (first run only) ---
if not exist venv (
    echo Creating venv...
    %PY% -m venv venv
)
call venv\Scripts\activate.bat
pip install -q -r requirements.txt

rem --- Bot token (asked once, saved to token.txt) ---
if not exist token.txt (
    set /p TOKEN_INPUT=Paste bot token from @BotFather and press Enter: 
    call echo %%TOKEN_INPUT%%> token.txt
)
set /p BOT_TOKEN=<token.txt

echo Bot is running. Close this window to stop it.
python bot.py
pause
