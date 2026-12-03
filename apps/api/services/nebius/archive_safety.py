"""Bounded extraction of untrusted repository snapshots."""
import io
import shutil
import tarfile
from pathlib import Path, PurePosixPath


def extract_repository_tarball(payload: bytes, destination: Path, max_bytes: int = 100_000_000, max_members: int = 10_000) -> None:
    total = 0
    seen = set()
    with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
        members = archive.getmembers()
        if len(members) > max_members:
            raise ValueError("Repository snapshot has too many entries")
        for member in members:
            name = PurePosixPath(member.name)
            if name.is_absolute() or not name.parts or any(part in ("..", ".") for part in name.parts):
                raise ValueError("Repository snapshot contains an unsafe path")
            if not (member.isfile() or member.isdir()):
                raise ValueError("Repository snapshot contains a link or special file")
            if str(name) in seen:
                raise ValueError("Repository snapshot contains duplicate paths")
            seen.add(str(name))
            total += member.size
            if total > max_bytes:
                raise ValueError("Repository snapshot exceeds size limit")
        for member in members:
            target = destination.joinpath(*PurePosixPath(member.name).parts)
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                source = archive.extractfile(member)
                if source is None:
                    raise ValueError("Repository snapshot contains an unreadable file")
                with source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
