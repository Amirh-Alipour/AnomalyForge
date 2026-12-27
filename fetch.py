"""Download VisA with integrity check, extracting just the four PCB subsets."""

import hashlib
import sys
import tarfile
import urllib.request
from pathlib import Path
from shutil import copyfileobj

URL = "https://amazon-visual-anomaly.s3.us-west-2.amazonaws.com/VisA_20220922.tar"
DIGEST = "2eb8690c803ab37de0324772964100169ec8ba1fa3f7e94291c9ca673f40f362"


def prepare(dest):
    dest.mkdir(exist_ok=True, parents=True)
    file = dest / "visa.tar"
    if not file.exists():
        print("Downloading VisA (1.93 GB)")
        part = file.with_suffix(".part")
        urllib.request.urlretrieve(URL, part)
        part.rename(file)
    with file.open("rb") as f:
        if hashlib.file_digest(f, "sha256").hexdigest() != DIGEST:
            raise ValueError(f"Check incomplete or changed archive at {file}")
    with tarfile.open(file) as tar:
        for member in tar:
            path = Path(member.name)
            if (
                member.isfile()
                and path.parts[0] in ("pcb1", "pcb2", "pcb3", "pcb4")
                and ".." not in path.parts
            ):
                out = dest / path
                out.parent.mkdir(parents=True, exist_ok=True)
                with tar.extractfile(member) as src, out.open("wb") as dst:
                    copyfileobj(src, dst)


if __name__ == "__main__":
    prepare(Path(sys.argv[1] if len(sys.argv) > 1 else "data"))
