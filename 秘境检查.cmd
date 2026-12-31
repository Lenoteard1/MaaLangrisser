@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0" || exit /b 1
echo MaaLangrisser v0.5.0 - 六大秘境检查，不执行扫荡
echo 请保持游戏在主城或世界地图，勿同时启动其他任务。
"D:\AutoGame\MAA-GB\python\python.exe" -B -X utf8 -u "%~dp0tools\mij.py" --live --inspect-all
set "rc=%errorlevel%"
echo 验证已结束，退出码 %rc%
pause
exit /b %rc%
