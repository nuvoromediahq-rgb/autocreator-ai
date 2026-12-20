"""Simple asyncio scheduler (no extra deps). Runs while the server process is alive.
Daily autopilot (research->video->SEO->publish), publishing queue, comment replies.
Note: free hosts sleep when idle; the autopilot runs when the server next wakes
after its scheduled time, and the day-guard prevents duplicates."""
import asyncio, datetime, time
from . import db

async def loop():
    last_research_day = None
    last_comments = 0.0
    last_drive = 0.0
    last_backup_retry = 0.0
    # Restart recovery: pichle process ke adhoore render jobs retry karo
    try:
        from . import jobs as _jobs
        for _prm in _jobs.recover_pending():
            from .documentary import generate_and_publish as _gen
            db.log("warn", "jobs", f"Restart recovery retry: {_prm}")
            asyncio.create_task(_gen(
                _prm.get("mode", "test"), topic_text=_prm.get("topic_text", ""),
                duration=_prm.get("duration", "short"),
                voice=_prm.get("voice", "aria"),
                hindi_subtitles=_prm.get("hindi_subtitles", True),
                style=_prm.get("style", "vox"),
                parent_job_id=_prm.get("parent_id")))
            break  # ek hi retry, single concurrency
    except Exception as e:
        db.log("error", "jobs", f"Recovery fail: {e}")
    while True:
        try:
            if db.get_setting("automation_enabled", "1") == "1":
                from .publish import run_queue
                await run_queue()
                from .autopilot import run_autopilot, run_comment_replies
                await run_autopilot()  # old text-card autopilot; stays off unless enabled
                from .documentary import maybe_run_slot
                await maybe_run_slot()  # colorful documentary slots 09/13/17/21 IST
                if time.time() - last_comments > 1800:
                    last_comments = time.time()
                    await run_comment_replies()
                if time.time() - last_backup_retry > 1800:
                    last_backup_retry = time.time()
                    from .backup import retry_failed
                    await retry_failed()  # failed Telegram/Drive backups
                if time.time() - last_drive > 3600:
                    last_drive = time.time()
                    from .drive import process_next
                    await process_next()
                today = datetime.date.today().isoformat()
                if db.get_setting("daily_research", "1") == "1" and last_research_day != today:
                    last_research_day = today
                    from .research import run_research
                    await asyncio.to_thread(run_research)
        except Exception as e:
            db.log("error", "scheduler", str(e))
        await asyncio.sleep(60)
