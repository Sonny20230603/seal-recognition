@echo off
chcp 65001 >nul
cd /d "E:\Hanjaproject"

echo ==================================================
echo  EVOBC ^& 한자 자형 변천 웹 서버를 시작합니다...
echo  브라우저 주소: http://127.0.0.1:8765/
echo  종료하려면 이 창을 닫거나 Ctrl+C를 누르세요.
echo ==================================================

start "" cmd /c "timeout /t 2 >nul & start http://127.0.0.1:8765/"
"E:\Hanjaproject\.venv\Scripts\python.exe" "E:\Hanjaproject\evobc_web.py"
pause
