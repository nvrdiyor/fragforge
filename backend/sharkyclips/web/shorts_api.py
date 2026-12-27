"""Review and render only the compact Shorts shown in the preview."""
import re

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from .. import shorts
from ..errors import SharkyClipsError
from . import state

router = APIRouter(prefix="/api/easy/projects/{project_id}/shorts")


def _selection(project_id, rating, count):
    from .easy import _hl, _project, ranked

    project = _project(project_id)
    hl = _hl(project)
    review = state.load_review(project, hl)
    candidates = ranked(project, hl, review)
    groups = shorts.plan([state.effective_cand(c, review) for c in candidates], rating, count,
                         float(project.load_meta().get("duration") or 0))
    return project, candidates, review, groups


@router.get("")
def preview(project_id: str, rating: str = "high", count: int = 1):
    project, _, _, groups = _selection(project_id, rating, count)
    files = sorted((project.dir / "shorts").glob("short-*.mp4"), key=lambda p: p.stat().st_mtime_ns, reverse=True)
    return {"groups": groups, "files": [p.name for p in files]}


@router.post("")
def create(project_id: str, body: dict):
    return submit(project_id, body).to_dict()


def submit(project_id: str, body: dict, job_id=None, attempt=1):
    from .easy import _app, pipeline_busy

    project, candidates, review, groups = _selection(project_id, body.get("rating"), body.get("count"))
    if pipeline_busy(project_id) or groups != body.get("groups"):
        raise SharkyClipsError("Analysis changed. Refresh the preview before rendering.")
    if not groups:
        raise SharkyClipsError("No matching moments.")
    jobs = _app().jobs

    def run(job):
        return shorts.render(project, groups, {c["id"]: c for c in candidates}, review,
                             lambda f: jobs.update(job, stage="rendering", progress=f))
    return jobs.submit("montage", "gpu", project_id, {"shorts": True, "count": len(groups),
                       "selection": {"rating": body["rating"], "count": body["count"], "groups": groups}}, run,
                       key=f"shorts:{project_id}", job_id=job_id, attempt=attempt)


@router.get("/{name}")
def download(project_id: str, name: str):
    from .easy import _project

    if not re.fullmatch(r"short-[0-9a-f]{32}\.mp4", name):
        raise HTTPException(404)
    path = _project(project_id).dir / "shorts" / name
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, media_type="video/mp4", filename=name)
