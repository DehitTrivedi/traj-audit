"""Download shards of nebius/SWE-agent-trajectories to data/nebius/."""

import argparse
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

# A fixed revision, so that everyone gets the same rows.
URL = (
    "https://huggingface.co/datasets/nebius/SWE-agent-trajectories/resolve/"
    "68195a1450865274106246d0d0296a1d6807b88e/data/{name}"
)
SHARD_COUNT = 12
FOLDER = Path(__file__).resolve().parent.parent / "data" / "nebius"


def fetch(shard: int, folder: Path) -> None:
    """Download one shard, unless it is already there.

    The data goes to a ".part" file that is renamed only when complete.
    """
    name = f"train-{shard:05d}-of-{SHARD_COUNT:05d}.parquet"
    target = folder / name
    if target.exists():
        print(f"{name}: already there")
        return
    part = folder / f"{name}.part"
    request = Request(URL.format(name=name), headers={"User-Agent": "traj-audit"})
    with urlopen(request, timeout=60) as response, open(part, "wb") as file:
        expected = int(response.headers["Content-Length"])
        shutil.copyfileobj(response, file)
    # A dropped connection can end the response early without raising an error.
    size = part.stat().st_size
    if size != expected:
        part.unlink()
        raise OSError(f"{name}: got {size} of {expected} bytes")
    part.rename(target)
    print(f"{name}: done")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--shards", nargs="+", type=int, choices=range(SHARD_COUNT),
        default=range(SHARD_COUNT), metavar="N", help="0 to 11 (default: all)",
    )
    args = parser.parse_args()
    FOLDER.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=3) as pool:
        # list() waits for every download and raises the first error.
        list(pool.map(lambda shard: fetch(shard, FOLDER), args.shards))


if __name__ == "__main__":
    main()
