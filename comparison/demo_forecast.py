"""Generate illustrative daily quotes for POST /forecast. No retailer data."""
from copy import deepcopy
from datetime import date, timedelta
import json
from pathlib import Path


def sample():
    basket = json.loads(Path(__file__).with_name("basket.json").read_text())
    today = date(2026, 12, 23)
    history = []
    for offset in range(26, 0, -1):
        stores = deepcopy(basket["stores"])
        stores[0]["offers"]["milk-toned-1L"]["price"] = 5800 if offset % 2 else 6200
        history.append({"day": (today - timedelta(days=offset)).isoformat(), "stores": stores})
    return {"as_of": today.isoformat(), "basket": basket, "history": history}


if __name__ == "__main__":
    print(json.dumps(sample()))
