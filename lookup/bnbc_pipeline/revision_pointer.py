"""Select and roll back a verified local discovery candidate using a single atomic pointer."""
import argparse
from contextlib import contextmanager
import json
import os
from pathlib import Path
import tempfile

from .ingest import digest


def revision(pointer, relative):
    folder = (pointer.parent / relative).resolve(strict=True)
    if not folder.is_dir() or not folder.is_relative_to(pointer.parent.resolve()):
        raise ValueError("Revision must be a directory inside the pointer directory")
    return folder


def validated(pointer, entry):
    folder = revision(pointer, entry["revision"])
    manifest = folder / "manifest.json"
    if digest(manifest) != entry["manifest_sha256"]:
        raise ValueError("Revision manifest changed")
    metadata = json.loads(manifest.read_text(encoding="utf-8"))
    if digest(folder / "payload-hashes.json") != metadata["payload_sha256"]:
        raise ValueError("Revision payload inventory changed")
    return folder


def verify_payload(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    payload = folder / "payload-hashes.json"
    if digest(payload) != manifest["payload_sha256"]:
        raise ValueError("Revision payload inventory changed")
    inventory = json.loads(payload.read_text(encoding="utf-8"))
    files = {file.relative_to(folder).as_posix() for file in folder.rglob("*") if file.is_file()}
    if files != inventory.keys() | {"manifest.json", "payload-hashes.json"}:
        raise ValueError("Revision payload file set changed")
    for relative, expected in inventory.items():
        path = folder / relative
        if not path.resolve().is_relative_to(folder.resolve()) or digest(path) != expected:
            raise ValueError(f"Lookup payload changed: {relative}")


@contextmanager
def pointer_update_lock(pointer):
    lock_path = pointer.with_name(f".{pointer.name}.lock")
    if lock_path.is_symlink():
        raise ValueError("Revision lock path must be a local file")
    with lock_path.open("a+b") as lock:
        lock.seek(0)
        try:
            if os.name == "nt":
                import msvcrt
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            raise BlockingIOError(f"Cannot acquire revision update lock for {pointer.name}: {exc}") from exc
        yield


def update(pointer, next_folder=None, receipt=None):
    pointer = pointer.resolve()
    pointer.parent.mkdir(parents=True, exist_ok=True)
    with pointer_update_lock(pointer):
        return _update_locked(pointer, next_folder, receipt)


def _update_locked(pointer, next_folder, receipt):
    previous = json.loads(pointer.read_text(encoding="utf-8")) if pointer.exists() else {}
    active = previous.get("active")
    if next_folder:
        next_folder = next_folder.resolve(strict=True)
        relative = next_folder.relative_to(pointer.parent).as_posix()
        proof = json.loads(receipt.read_text(encoding="utf-8"))
        if proof.get("scope") != "candidate package integrity, source page accounting and both-route pilot regression":
            raise ValueError("Expected the full candidate verification receipt")
        target = {"revision": relative, "manifest_sha256": proof["manifest_sha256"]}
        if target == active:
            verify_payload(validated(pointer, target))
            return previous
    else:
        target = previous.get("previous")
        if not target:
            raise ValueError("No previous revision has been recorded")
    folder = validated(pointer, target)
    verify_payload(folder)
    result = {"scope": "local discovery candidate", "active": target, "previous": active}
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="\n", dir=pointer.parent,
                                     prefix=f".{pointer.stem}-", suffix=".next", delete=False) as staging:
        staging.write(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n")
        path = Path(staging.name)
    try:
        path.replace(pointer)
    finally:
        path.unlink(missing_ok=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pointer", type=Path)
    actions = parser.add_subparsers(dest="action", required=True)
    activate = actions.add_parser("activate")
    activate.add_argument("revision", type=Path)
    activate.add_argument("receipt", type=Path)
    actions.add_parser("rollback")
    args = parser.parse_args()
    try:
        value = update(args.pointer, getattr(args, "revision", None), getattr(args, "receipt", None))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Revision selection failed: {exc}\n")
    print(json.dumps(value, ensure_ascii=False))


if __name__ == "__main__":
    main()
