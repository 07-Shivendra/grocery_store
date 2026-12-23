"""Compare location-specific grocery quotes. Money is in integer paise."""
import subprocess
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, PositiveInt, model_validator


class Model(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


class Offer(Model):
    # The SKU identifies an exact brand, variant and pack size across retailers.
    price: NonNegativeInt
    stock: NonNegativeInt
    discount: NonNegativeInt = 0

    @model_validator(mode="after")
    def check_discount(self):
        if self.discount > self.price:
            raise ValueError("Unit discount exceeds unit price")
        return self


class Store(Model):
    name: str = Field(min_length=1)
    location: str = Field(min_length=1)
    delivery_fee: NonNegativeInt
    offers: dict[str, Offer]


class Basket(Model):
    location: str = Field(min_length=1)
    items: dict[str, PositiveInt] = Field(min_length=1, max_length=200)
    stores: list[Store] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def check_identifiers(self):
        if any(not sku.strip() for sku in self.items):
            raise ValueError("Each product needs a SKU")
        names = [s.name.casefold() for s in self.stores if s.location == self.location]
        if len(names) != len(set(names)):
            raise ValueError("Duplicate retailer quote for this location")
        return self


app = FastAPI(title="Grocery basket comparison")


def plan(items: dict[str, int], stores: tuple[Store, ...]):
    lines = []
    fees = {}
    for sku, count in items.items():
        choices = []
        for store in stores:
            offer = store.offers.get(sku)
            if offer and offer.stock >= count:
                choices.append((offer.price - offer.discount, store.name, store.delivery_fee))
        if not choices:
            return None
        unit_price, retailer, fee = min(choices)
        fees[retailer] = fee
        lines.append({"sku": sku, "quantity": count, "store": retailer,
                      "line_total": unit_price * count})
    subtotal = sum(line["line_total"] for line in lines)
    return {"lines": lines, "subtotal": subtotal, "delivery_fees": fees,
            "total": subtotal + sum(fees.values())}


@app.post("/compare")
def compare(basket: Basket):
    """Rank feasible baskets, preferring fewer deliveries on ties."""
    stores = [s for s in basket.stores if s.location == basket.location]
    singles = []
    best = None
    # For a fixed subset, unit discounts make each line independent. Every
    # possible set of paid delivery fees is covered by one of these subsets.
    for size in range(1, len(stores) + 1):
        for subset in combinations(stores, size):
            candidate = plan(basket.items, subset)
            if candidate is None:
                continue
            if size == 1:
                singles.append(candidate)
            if best is None or candidate["total"] < best["total"]:
                best = candidate

    missing = [sku for sku, count in basket.items.items()
               if not any(sku in s.offers and s.offers[sku].stock >= count for s in stores)]
    return {"location": basket.location, "unit": "INR paise", "best": best,
            "single_store": sorted(singles, key=lambda order: order["total"]),
            "missing": missing}


class Snapshot(Model):
    day: date = Field(strict=False)
    stores: list[Store] = Field(min_length=1, max_length=4)

    @model_validator(mode="after")
    def unique_quotes(self):
        keys = {(s.location, s.name.casefold()) for s in self.stores}
        if len(keys) != len(self.stores):
            raise ValueError("Duplicate store at one location on the same day")
        return self


class ForecastRequest(Model):
    as_of: date = Field(strict=False)
    basket: Basket
    history: list[Snapshot] = Field(max_length=90)

    @model_validator(mode="after")
    def historical_dates(self):
        days = {s.day for s in self.history}
        if len(days) != len(self.history) or any(d >= self.as_of for d in days):
            raise ValueError("Supply unique dates strictly before as_of")
        if self.as_of == date.max:
            raise ValueError("Forecast day out of range")
        return self


def indicators(series):
    if not series:
        return []
    data = "".join(" ".join(map(str, prices)) + "\n" for prices in series)
    try:
        result = subprocess.run([str(Path(__file__).with_name("price_engine"))],
                                input=data, capture_output=True, text=True,
                                timeout=5, check=True)
    except (OSError, subprocess.SubprocessError) as exc:
        raise HTTPException(503, "Price engine unavailable. Check the C++ build.") from exc
    return [tuple(map(float, line.split())) for line in result.stdout.splitlines()]


@app.post("/forecast")
def forecast(request: ForecastRequest):
    """Estimate next-day prices from daily quotes. Stock and delivery fees stay fixed."""
    basket = request.basket
    daily = {}
    for snapshot in request.history:
        daily[snapshot.day] = {s.name.casefold(): s for s in snapshot.stores
                               if s.location == basket.location}

    projected = basket.model_copy(deep=True)
    ready, pending = [], []
    for store in projected.stores:
        if store.location != basket.location:
            continue
        for sku, quantity in basket.items.items():
            current = store.offers.get(sku)
            if current is None or current.stock < quantity:
                continue
            prices = [current.price - current.discount]
            for offset in range(1, min(len(daily) + 1, request.as_of.toordinal())):
                past = daily.get(request.as_of - timedelta(days=offset), {}).get(store.name.casefold())
                offer = past.offers.get(sku) if past else None
                if not offer or not offer.stock:
                    break
                prices.append(offer.price - offer.discount)
            info = {"store": store.name, "sku": sku, "days": len(prices), "today": prices[0]}
            if len(prices) < 27:
                pending.append(info)
                del store.offers[sku]
            else:
                ready.append((info, current, prices[::-1]))

    estimates = []
    results = indicators([prices for _, _, prices in ready])
    for (info, offer, _), (dma, rsi, dma_error, last_error) in zip(ready, results, strict=True):
        use_dma = dma_error < last_error
        offer.price = int(dma + 0.5) if use_dma else info["today"]
        offer.discount = 0
        estimates.append({**info, "estimate": offer.price, "dma20": dma, "rsi14": round(rsi, 2),
                          "method": "dma20" if use_dma else "last_price",
                          "validation_mae": {"dma20": round(dma_error / 7, 2),
                                             "last_price": round(last_error / 7, 2)}})
    return {"forecast_date": request.as_of + timedelta(days=1), "location": basket.location,
            "unit": "INR paise", "today": compare(basket)["best"],
            "projected": compare(projected)["best"], "estimates": estimates,
            "insufficient_history": pending}
