"""In-memory job store (for development). Replace with Redis for production."""

from datetime import datetime
from threading import Lock
from typing import Any, Optional


class JobStore:
    """Thread-safe in-memory job storage."""

    def __init__(self):
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = Lock()

    def create_job(
        self,
        job_id: str,
        image_path: str,
        created_at: datetime,
    ) -> dict[str, Any]:
        """Create a new job record."""
        with self._lock:
            job = {
                "job_id": job_id,
                "image_path": image_path,
                "status": "pending",
                "progress": 0,
                "created_at": created_at,
                "updated_at": created_at,
            }
            self._jobs[job_id] = job
            return job

    def get_job(self, job_id: str) -> Optional[dict[str, Any]]:
        """Get a job by ID."""
        with self._lock:
            return self._jobs.get(job_id)

    def update_job(self, job_id: str, **updates) -> Optional[dict[str, Any]]:
        """Update job fields."""
        with self._lock:
            if job_id not in self._jobs:
                return None
            self._jobs[job_id].update(updates)
            return self._jobs[job_id]

    def list_jobs(self, limit: int = 100) -> list[dict[str, Any]]:
        """List recent jobs."""
        with self._lock:
            jobs = sorted(
                self._jobs.values(),
                key=lambda j: j["created_at"],
                reverse=True,
            )
            return jobs[:limit]


# Singleton instance
_store: Optional[JobStore] = None


def get_job_store() -> JobStore:
    """Get the singleton job store instance."""
    global _store
    if _store is None:
        _store = JobStore()
    return _store
