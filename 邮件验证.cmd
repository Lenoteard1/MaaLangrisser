@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
echo MaaLangrisser v0.3.0 - 仅验证一次邮件领取
echo 请保持游戏在主城，勿同时启动其他任务。
"D:\AutoGame\MAA-GB\python\python.exe" -B -X utf8 -u "%~dp0tools\mail.py" --claim
set "rc=%errorlevel%"
echo 验证已结束，退出码 %rc%
pause
exit /b %rc%
