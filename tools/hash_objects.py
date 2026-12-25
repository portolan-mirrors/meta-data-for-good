#!/usr/bin/env python3
"""Stream objects from the publisher's bucket and record their sha256.

Reads `key<TAB>size<TAB>etag` lines and appends `key<TAB>etag<TAB>size<TAB>sha256`
to OUT. A key already in OUT at the same ETag is skipped, so a rerun resumes
and a sync hashes only new or changed objects. Nothing is written to disk but
the digest.

    python tools/hash_objects.py LISTING.tsv OUT.tsv [--workers 16]
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE = "https://dataforgood-fb-data.s3.us-east-1.amazonaws.com/"


def sha256_of(key: str, size: int) -> str:
    for attempt in range(6):
        try:
            h, n = hashlib.sha256(), 0
            with urllib.request.urlopen(BASE + urllib.request.quote(key), timeout=300) as r:
                while chunk := r.read(8 << 20):
                    h.update(chunk)
                    n += len(chunk)
            if n != size:
                raise RuntimeError(f"{key}: read {n} bytes, listing says {size}")
            return h.hexdigest()
        except Exception:
            if attempt == 5:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError


def load(out: Path) -> dict[str, str]:
    done = {}
    if out.exists():
        for line in out.read_text().splitlines():
            key, etag, _size, _sha = line.split("\t")
            done[key] = etag
    return done


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("listing")
    ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=16)
    a = ap.parse_args()
    out = Path(a.out)
    done = load(out)
    jobs = []
    for line in Path(a.listing).read_text().splitlines():
        key, size, etag = line.split("\t")
        if done.get(key) != etag:
            jobs.append((key, int(size), etag))
    print(f"{len(jobs)} objects to hash, {sum(j[1] for j in jobs) / 1e9:.1f} GB", flush=True)
    with out.open("a") as f, ThreadPoolExecutor(a.workers) as ex:
        futs = {ex.submit(sha256_of, k, s): (k, s, e) for k, s, e in jobs}
        for i, fut in enumerate(as_completed(futs), 1):
            k, s, e = futs[fut]
            f.write(f"{k}\t{e}\t{s}\t{fut.result()}\n")
            f.flush()
            if i % 100 == 0:
                print(f"{i}/{len(jobs)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
