"""Launch only the pinned review copy with its own writable folders."""
from pathlib import Path
import os
import tempfile


def prepare(root):
    if root.name.lower() != "review":
        raise RuntimeError("請由 Start-Review.cmd 啟動 work/review")
    projects = root / "private" / "projects"
    scratch = root / "private" / "temp"
    for p in (projects, scratch):
        p.mkdir(parents=True, exist_ok=True)
    os.environ["TEMP"] = os.environ["TMP"] = tempfile.tempdir = str(scratch)
    os.chdir(projects)
    return projects


if __name__ == "__main__":
    projects = prepare(Path(__file__).resolve().parent)
    from studio import Studio

    class Review(Studio):
        review_dir = projects

    Review().mainloop()
