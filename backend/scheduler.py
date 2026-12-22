"""Lean scheduler: only the publish queue. Nothing else auto-runs."""
import asyncio
from . import db

async def loop():
    while True:
        try:
            from .publish import run_queue
            await run_queue()
        except Exception as e:
            db.log("error", "scheduler", str(e))
        await asyncio.sleep(30)
