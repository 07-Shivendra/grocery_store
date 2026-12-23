"""Compare location-specific grocery quotes. Money is in integer paise."""
from itertools import combinations

from fastapi import FastAPI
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
