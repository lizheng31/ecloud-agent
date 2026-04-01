@echo off
chcp 65001 >nul
set ECLOUD_AK=WVG770HRR2GXK4CDOXPE
set ECLOUD_SK=0FBGQ5SFbS...
cd /d %~dp0
python lts_alarm_query.py --action=rules --json
pause
