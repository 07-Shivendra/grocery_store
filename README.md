# Grocery price comparison

Which store has the lowest total for a shopping list at a given delivery address? The [FastAPI comparison service](comparison/main.py) evaluates up to four retailer quotes and returns the cheapest complete basket, including the option to split purchases across stores.

## Example

The [sample request](comparison/basket.json) uses illustrative prices for toned milk, basmati rice and eggs.

| Where to buy | Items | Delivery | Total |
| --- | ---: | ---: | ---: |
| Store A | ₹262 | ₹25 | ₹287 |
| Store B | ₹255 | ₹20 | **₹275** |
| Milk and eggs at A, rice at B | ₹247 | ₹45 | ₹292 |

Buying all three items at B saves ₹17 compared with choosing the lowest shelf price for every item. Change both fees to 100 paise in the example and the split order wins at ₹249.

## Run the comparison

Requires Python 3.12. The forecast and its tests also use a C++17 compiler. The example and tests run locally without retailer accounts or a database.

```sh
cd comparison
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
c++ -std=c++17 -O2 -Wall -Wextra price_engine.cpp -o price_engine
.venv/bin/python -m unittest -v
.venv/bin/python -m uvicorn main:app --port 8000
```

Run this from the repository root in another terminal or use [Swagger UI](http://localhost:8000/docs).

```sh
curl -s http://localhost:8000/compare -H 'Content-Type: application/json' --data-binary @comparison/basket.json
```

## How pricing works

- The caller supplies a location ID, exact product IDs including variant and pack size, requested quantities and location-specific quotes. Prices, per-unit discounts and delivery fees are integer paise.
- For each nonempty subset of stores, choose the cheapest eligible offer for each line. A single store must have enough stock for the full line. Add delivery once per used store. Four stores require at most 15 subsets.
- This gives the minimum under fixed delivery fees and independent unit discounts. Coupons with spending thresholds require a different cost model.
- The response includes the recommended allocation, complete single-store alternatives and missing items. An unfillable basket returns `best: null`.

[Seven API tests](comparison/test_compare.py) cover stock, location, exact pack matching, discounts, quantities and split deliveries.

## Estimate tomorrow’s basket

Run the server above, then try the synthetic example from `comparison/`.

```sh
.venv/bin/python demo_forecast.py | curl -sS http://localhost:8000/forecast -H 'Content-Type: application/json' --data-binary @-
```

The example alternates Store A milk between ₹58 and ₹62. Its estimate is ₹60. Store B still has the cheapest full basket at ₹275. These figures illustrate the calculation only.

For real observations, save a trusted basket in the same format as `basket.json` once per local calendar day at a consistent time. Use an opaque service-area ID and a separate private directory per location. For example, from `comparison/` with a real quote file and its observation date:

```sh
.venv/bin/python record_quotes.py /path/to/quotes.json 2026-12-23 .quotes/area1 > history.local.json
curl -sS http://localhost:8000/forecast -H 'Content-Type: application/json' --data-binary @history.local.json
```

The recorder refuses duplicate dates. It reads up to 90 consecutive earlier snapshots. The API itself stores nothing. POST `/forecast` accepts `as_of`, today's `basket` and a `history` array of objects containing `day` (YYYY-MM-DD) and `stores` in the comparison format. Use the generated request to retry without recording twice.

- Each retailer, location and exact SKU needs 27 consecutive in-stock daily net prices including today. A gap or stockout restarts the count. Today's stock must cover the requested quantity.
- The [C++ engine](comparison/price_engine.cpp) adapts the trading simulator's 20-day moving average and 14-day Wilder RSI. Flat prices give neutral RSI of 50. RSI is descriptive only.
- For each of the last seven days, predict using only prior prices. Use the rounded moving average tomorrow only when it beats the previous price on mean absolute error in paise. The reported errors measure model selection on these seven days. Independent forecast accuracy remains untested.
- `projected` reruns basket optimization on eligible estimates with today's fees and stock held fixed. Check `insufficient_history` for omitted offers. A null projection means no complete forecast basket is available. Prices, promotions and delivery conditions can change.

## Project status

The comparison API works with supplied quotes. Live retailer feeds, automatic product matching and checkout integration are planned. The [RAG research project](https://github.com/07-Shivendra/Rag-Document-Q-A-system) is separate work for future semantic search.

The original React and Express storefront remains available in [frontend](frontend) and [backend](backend). It uses its own MongoDB catalog and cart. To run it, start local MongoDB, copy `backend/.env.example` to `backend/.env`, set a private random JWT secret and use port 5001 for the API. Run `npm ci` and `node server.js` in `backend`, then `npm ci` and `npm run dev` in `frontend`. The optional `node seeder.js` replaces the product collection, so use it only with a disposable local database.
