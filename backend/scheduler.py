"""Simple asyncio scheduler (no extra deps). Runs while the server process is alive.
For phone/laptop-off automation use GitHub Actions workflows or a hosted server - see README."""
import asyncio, datetime
from . import db

async def loop():
    last_research_day = None
    while True:
        try:
            if db.get_setting("automation_enabled", "1") == "1":
                from .publish import run_queue
                await run_queue()
                today = datetime.date.today().isoformat()
                if db.get_setting("daily_research", "1") == "1" and last_research_day != today:
                    last_research_day = today
                    from .research import run_research
                    await asyncio.to_thread(run_research)
        except Exception as e:
            db.log("error", "scheduler", str(e))
        await asyncio.sleep(60)
