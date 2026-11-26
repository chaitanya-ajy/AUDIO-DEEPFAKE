"""Simple asyncio-based background job queue.

Processes jobs in the event loop without blocking the FastAPI server.
Uses in-memory storage with optional Redis persistence if configured.
"""

import asyncio
import json
import logging
import os
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# In-memory job storage (fallback; Redis can be swapped in later)
# ---------------------------------------------------------------------------

_jobs: Dict[str, Dict[str, Any]] = {}

RETRY_DELAY_SECONDS = int(os.environ.get("QUEUE_RETRY_DELAY_SECONDS", "5"))
MAX_RETRIES = int(os.environ.get("QUEUE_RETRY_MAX", "3"))


def submit(
    name: Optional[str] = None,
    loader: Optional[Callable[..., Any]] = None,
    args: Optional[Tuple] = None,
    kwargs: Optional[Dict[str, Any]] = None,
    ttl_seconds: Optional[int] = None,
) -> str:
    """Submit a new job to the queue.

    Returns a job_id that can be polled with ``get(job_id)`` or
    ``poll(job_id)``.
    """
    job_id = str(uuid.uuid4())
    if args is None:
        args = ()
    if kwargs is None:
        kwargs = {}

    # Determine if job is CPU/IO-bound and set a reasonable default ttl
    if ttl_seconds is None:
        ttl_seconds = 300  # 5 minute default

    _jobs[job_id] = {
        "id": job_id,
        "name": name or "unnamed_job",
        "status": "pending",
        "loader": loader,
        "args": args,
        "kwargs": kwargs,
        "created_at": time.time(),
        "updated_at": time.time(),
        "retry_count": 0,
        "ttl_seconds": ttl_seconds,
    }

    logger.info("Job submitted: %s (id=%s)", _jobs[job_id]["name"], job_id)
    return job_id


def get(job_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve a job's current state. Returns None if job_id is unknown."""
    return _jobs.get(job_id)


def poll(
    job_id: str,
    timeout: Optional[float] = None,
    check_interval: float = 0.5,
) -> Tuple[Optional[Dict[str, Any]], bool]:
    """Poll a job until it reaches a terminal state or timeout.

    Returns ``(job_info, finished)`` where *finished* is True if the job
    completed, failed, or timed out.
    """
    deadline = time.time() + (timeout or 120)
    while time.time() < deadline:
        job = _jobs.get(job_id)
        if job is None:
            return None, False

        status = job.get("status")
        if status in ("completed", "failed", "cancelled", "expired"):
            return job, True

        # Check TTL expiry
        ttl = job.get("ttl_seconds")
        if ttl and (time.time() - job.get("created_at", time.time()) > ttl):
            job["status"] = "expired"
            return job, True

        job = _jobs.get(job_id)
        if job:
            job["updated_at"] = time.time()
        time.sleep(check_interval)

    # Timed out — return last known state
    job = _jobs.get(job_id)
    if job:
        return job, False
    return None, False


def remove(job_id: str) -> bool:
    """Remove a pending job from the queue."""
    if job_id in _jobs:
        del _jobs[job_id]
        logger.info("Job removed: %s", job_id)
        return True
    return False


def enumerate_jobs() -> List[Dict[str, Any]]:
    """Return all jobs (mostly for debugging / admin)."""
    return list(_jobs.values())


# ---------------------------------------------------------------------------
# Background worker
# ---------------------------------------------------------------------------

_worker_task: Optional[asyncio.Task] = None


async def _worker() -> None:
    """Background task that processes pending jobs. Runs in the event loop."""
    while True:
        try:
            # Find first pending job
            pending = [
                jid for jid, j in _jobs.items()
                if j["status"] == "pending"
            ]

            if not pending:
                await asyncio.sleep(1.0)
                continue

            job_id = pending[0]
            job = _jobs[job_id]

            logger.info("Processing job: %s (id=%s)", job["name"], job_id)
            job["status"] = "running"
            job["started_at"] = time.time()
            job["updated_at"] = time.time()

            try:
                result = await asyncio.get_event_loop().run_in_executor(
                    None,
                    _execute_loader,
                    job["loader"],
                    job["args"],
                    job["kwargs"],
                )
                job["status"] = "completed"
                job["result"] = result
                job.pop("error", None)
                job["completed_at"] = time.time()
                logger.info("Job completed: %s", job_id)
            except Exception as exc:  # noqa: BLE001
                job["error"] = str(exc)
                job["retry_count"] = job.get("retry_count", 0) + 1
                if job["retry_count"] <= MAX_RETRIES:
                    job["status"] = "pending"
                    logger.exception(
                        "Job failed: %s (retry %s/%s in %ss)",
                        job_id,
                        job["retry_count"],
                        MAX_RETRIES,
                        RETRY_DELAY_SECONDS,
                    )
                    # Keep the worker from immediately picking the job up again.
                    await asyncio.sleep(RETRY_DELAY_SECONDS)
                else:
                    job["status"] = "failed"
                    job["failed_at"] = time.time()
                    logger.exception("Job failed permanently after %s attempts: %s", MAX_RETRIES + 1, job_id)
            finally:
                job["updated_at"] = time.time()

        except asyncio.CancelledError:
            break
        except Exception as exc:  # noqa: BLE001
            logger.exception("Worker error: %s", exc)
            await asyncio.sleep(1.0)


def _execute_loader(
    loader: Callable[..., Any],
    args: Tuple[Any, ...],
    kwargs: Dict[str, Any],
) -> Any:
    """Synchronously execute a loader function. Meant to be called from
    ``run_in_executor`` so it doesn't block the event loop."""
    if loader is None:
        raise ValueError("No loader function provided")
    try:
        return loader(*args, **kwargs)
    except Exception as exc:
        raise RuntimeError(f"Loader execution failed: {exc}") from exc


def start_worker() -> asyncio.Task:
    """Start the background job processor. Returns the asyncio.Task."""
    global _worker_task
    if _worker_task is None or _worker_task.done():
        _worker_task = asyncio.create_task(_worker())
        logger.info("Background job worker started")
    return _worker_task


def stop_worker() -> None:
    """Stop the background job worker."""
    global _worker_task
    if _worker_task and not _worker_task.done():
        _worker_task.cancel()
        logger.info("Background job worker stopped")
