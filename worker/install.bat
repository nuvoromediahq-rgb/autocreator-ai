@echo off
title AutoCreator PC Worker Install
echo === Node check ===
where node >nul 2>nul || (echo Node.js nahi mila. https://nodejs.org se LTS install karo, phir dobara chalao. & pause & exit /b 1)
node --version
echo === Python check ===
where python >nul 2>nul || (echo Python nahi mila. https://python.org se install karo, Add to PATH tick karo. & pause & exit /b 1)
python --version
echo === FFmpeg check ===
where ffmpeg >nul 2>nul || (echo FFmpeg nahi mila. winget install Gyan.FFmpeg chalao ya ffmpeg.org se lo. & pause & exit /b 1)
ffmpeg -version | findstr version
echo === npm install (Remotion + Google GenAI) ===
call npm install remotion @remotion/cli @remotion/renderer @google/genai
if not exist .env (
  echo PORT=8790> .env
  echo REMOTION_ENTRY=src/index.jsx>> .env
  echo REMOTION_COMP=Documentary>> .env
  echo # Keys yahan dalo, kisi ko mat bhejo>> .env
  echo GEMINI_API_KEY=>> .env
  echo VEO_API_KEY=>> .env
  echo META_VIDEO_API_KEY=>> .env
)
mkdir renders 2>nul
echo.
echo Done! Worker chalane ke liye: start.bat
echo Website me RENDER_WORKER_URL me apne PC ka public URL dalna hoga
echo (same network / tunnel). Bina iske website local engine hi use karegi.
pause
