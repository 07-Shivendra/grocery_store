"""Archive one trusted daily basket per location and emit a forecast request."""
import argparse
from datetime import date, timedelta
from pathlib import Path

from main import Basket, ForecastRequest, Snapshot


def record(folder: Path, day: date, basket: Basket):
    if any(store.location != basket.location for store in basket.stores):
        raise ValueError("Use one location per archive")
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    history = []
    for offset in range(1, min(91, day.toordinal())):
        previous = day - timedelta(days=offset)
        path = folder / f"{previous}.json"
        if not path.exists():
            break
        snapshot = Snapshot.model_validate_json(path.read_bytes())
        if snapshot.day != previous or any(s.location != basket.location for s in snapshot.stores):
            raise ValueError("Archive date or location mismatch")
        history.append(snapshot)
    request = ForecastRequest(as_of=day, basket=basket, history=history)
    snapshot = Snapshot(day=day, stores=basket.stores)
    with (folder / f"{day}.json").open("x") as file:
        file.write(snapshot.model_dump_json())
    return request


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("basket", type=Path)
    parser.add_argument("day", type=date.fromisoformat)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    basket = Basket.model_validate_json(args.basket.read_bytes())
    print(record(args.archive, args.day, basket).model_dump_json())
