# AutoCreator PC Render Worker (Windows)

Free Render server par Remotion nahi chalta (RAM/license), isliye render
apne PC par karo aur website ko worker se jodo.

## Install (one-click)
1. Node.js LTS, Python, FFmpeg install karo.
2. `install.bat` double-click karo - checks + `npm install remotion
   @remotion/cli @remotion/renderer @google/genai` + `.env` ban jayega.
3. `.env` me keys dalo (kisi ko mat bhejo, chat me kabhi nahi).
4. `src/` me apni Remotion composition banao, `.env` me
   `REMOTION_ENTRY` aur `REMOTION_COMP` sahi karo.
5. `start.bat` chalao. Health: http://localhost:8790/health

## Website se jodna
Website hosting env me `RENDER_WORKER_URL` = worker ka reachable URL
(tunnel jaise Cloudflare Tunnel / Tailscale, ya same network IP).
Bina iske website apna free local PIL+FFmpeg engine use karti hai.

## API
- `GET /health` - worker status
- `POST /render {topic, style, ...}` - job queue, job_id milta hai
- `GET /jobs`, `GET /jobs/<id>` - progress/status/error/output
- `GET /logs` - worker logs
- Fail job ek baar auto-retry hota hai. REMOTION_ENTRY na ho to job
  honest error ke saath fail hota hai - fake render kabhi nahi.

## License
Remotion: individuals aur chhoti companies ke liye free, badi company
ke liye paid license - remotion.dev/license check karo.
