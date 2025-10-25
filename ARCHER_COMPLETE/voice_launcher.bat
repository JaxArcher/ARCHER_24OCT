# ======================================================================
# File: D:\AI\video_launcher.bat
# ======================================================================

@echo off
cd /d D:\AI\ARCHER
call .venv\Scripts\activate
rem use your preferred fast-whisper size; you already set base.en in User env, this line is optional
set FAST_WHISPER_MODEL=base.en
python voice_launcher.py