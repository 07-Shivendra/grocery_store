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

Requires Python 3.12. The example and tests run locally without retailer accounts or a database.

```sh
cd comparison
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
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

## Project status

The comparison API works with supplied quotes. Live retailer feeds, automatic product matching and checkout integration are planned. The [RAG research project](https://github.com/07-Shivendra/Rag-Document-Q-A-system) is separate work for future semantic search.

The original React and Express storefront remains available in [frontend](frontend) and [backend](backend). It uses its own MongoDB catalog and cart. To run it, start local MongoDB, copy `backend/.env.example` to `backend/.env`, set a private random JWT secret and use port 5001 for the API. Run `npm ci` and `node server.js` in `backend`, then `npm ci` and `npm run dev` in `frontend`. The optional `node seeder.js` replaces the product collection, so use it only with a disposable local database.
