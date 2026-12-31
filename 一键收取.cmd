@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
echo MaaLangrisser v0.4.0 - 浮空、神契、好友赠领、每日奖励
echo 请保持游戏在主城，勿同时启动其他任务。
"D:\AutoGame\MAA-GB\python\python.exe" -B -X utf8 -u "%~dp0tools\daily.py" --live
set "rc=%errorlevel%"
echo 验证已结束，退出码 %rc%
pause
exit /b %rc%
