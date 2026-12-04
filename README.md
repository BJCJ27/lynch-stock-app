# Lynch Stock Checker

A full-stack app that looks up a US stock by ticker and shows the metrics Peter Lynch used to spot growth at a fair price:

- **Growth rate:** 1-year growth in net income, computed from the last two annual income statements
- **P/E ratio:** trailing price-to-earnings
- **PEG ratio:** P/E ÷ growth rate. Lynch looked for companies whose growth beats their P/E, meaning a PEG under 1.

If the ticker isn't found, the app shows an error pop-up.

Users can also **favorite** stocks. Favorites are stored in **DynamoDB** along with each stock's industry (sector), shown with live metrics, and can be **filtered by industry** using a DynamoDB global secondary index (GSI).

## Paper prototype

| Search | Results |
| --- | --- |
| ![Search](docs/1-search.jpg) | ![Results](docs/2-results.jpg) |

| Error pop-up | Favorites |
| --- | --- |
| ![Error](docs/3-error.jpg) | ![Favorites](docs/4-favorites.jpg) |

## Tech stack

| Layer | Tool |
| --- | --- |
| Backend | Python, FastAPI, Uvicorn |
| Data | [yfinance](https://pypi.org/project/yfinance/) (Yahoo Finance) |
| Database | Amazon DynamoDB (boto3), with a GSI on sector |
| Frontend | React 19, Vite |
| Tests | pytest and moto (backend), Vitest and React Testing Library (frontend) |

## Project structure

```
lynch-stock-app/
├── backend/
│   ├── app.py            # FastAPI server and routes
│   ├── metrics.py        # Growth rate, P/E, PEG logic
│   ├── favorites.py      # DynamoDB (and in-memory) favorites storage
│   ├── requirements.txt
│   └── tests/
│       ├── conftest.py       # Shared fakes and fixtures
│       ├── test_metrics.py   # Metric math and stock lookup
│       └── test_favorites.py # DynamoDB store and favorites API
├── frontend/
│   ├── index.html            # Vite entry page
│   ├── package.json
│   ├── vite.config.js        # Dev server, /api proxy, test config
│   └── src/
│       ├── main.jsx          # Mounts <App /> into the page
│       ├── App.jsx           # App state: search, favorites, errors
│       ├── App.css
│       ├── api.js            # All calls to the backend
│       ├── utils.js          # Number formatting, Lynch verdict
│       ├── components/
│       │   ├── SearchBar.jsx
│       │   ├── ResultCard.jsx
│       │   ├── Favorites.jsx
│       │   └── ErrorModal.jsx
│       ├── App.test.jsx      # User-flow tests with a mocked backend
│       └── utils.test.js
├── docs/                     # Paper prototype
├── .gitignore
└── README.md
```

## Getting started

**Requirements:** Python 3.10+, Node.js 20+

### 1. Backend (terminal 1)

```bash
git clone https://github.com/BJCJ27/lynch-stock-app.git
cd lynch-stock-app/backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app:app --reload        # see Database setup below first
```

The API runs at http://localhost:8000. No stock API key is needed.

### 2. Frontend (terminal 2)

```bash
cd lynch-stock-app/frontend
npm install
npm run dev
```

Open **http://localhost:5173**. Vite forwards `/api` requests to the backend on port 8000.

### Production build

```bash
cd frontend
npm run build                   # outputs frontend/dist/
```

With `frontend/dist/` built, the backend serves the whole app at **http://localhost:8000**, with no separate frontend server.

### Database setup

Pick one option before starting the server. On first run, the app creates the `LynchFavorites` table and its GSI if they don't exist.

**Option A: AWS DynamoDB**

```bash
aws configure                     # or set AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY
export AWS_REGION=us-east-1
uvicorn app:app --reload
```

**Option B: DynamoDB Local (no AWS account)**

```bash
docker run -p 8001:8000 amazon/dynamodb-local
export DYNAMODB_ENDPOINT=http://localhost:8001
export AWS_ACCESS_KEY_ID=local AWS_SECRET_ACCESS_KEY=local AWS_REGION=us-east-1
uvicorn app:app --reload
```

**Option C: In-memory (quick demo, favorites reset on restart)**

```bash
FAVORITES_BACKEND=memory uvicorn app:app --reload
```

### Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `FAVORITES_BACKEND` | `dynamodb` | `dynamodb` or `memory` |
| `DYNAMODB_TABLE` | `LynchFavorites` | Table name |
| `DYNAMODB_ENDPOINT` | (none) | Set for DynamoDB Local |
| `AWS_REGION` | `us-east-1` | AWS region |
| `VITE_API_BASE` | (none) | Frontend only: backend URL if it isn't on the same host |

## API

### `GET /api/stock/{ticker}`

```bash
curl http://localhost:8000/api/stock/AAPL
```

```json
{
  "ticker": "AAPL",
  "name": "Apple Inc.",
  "sector": "Technology",
  "industry": "Consumer Electronics",
  "net_income_previous": 93736000000.0,
  "net_income_latest": 112010000000.0,
  "growth_rate": 19.5,
  "pe_ratio": 36.1,
  "peg_ratio": 1.85,
  "meets_lynch_target": false,
  "is_favorite": false
}
```

Values above are illustrative; live numbers change daily.

| Status | Meaning |
| --- | --- |
| 200 | Metrics returned |
| 404 | Ticker not found or has no income statement data |

### Favorites

| Method and path | What it does |
| --- | --- |
| `POST /api/favorites/{ticker}` | Validates the ticker, then saves it with its sector. 201, or 404 if not found. |
| `DELETE /api/favorites/{ticker}` | Removes a favorite. 404 if it wasn't saved. |
| `GET /api/favorites` | All favorites, each with live growth rate, P/E, and PEG |
| `GET /api/favorites?sector=Technology` | Favorites in one sector (DynamoDB GSI query) |
| `GET /api/sectors` | Distinct sectors among favorites, for the filter dropdown |

### `GET /api/health`

Returns `{"status": "ok"}`.

## How the metrics are calculated

```
Growth rate = (Latest net income − Previous net income) / |Previous net income| × 100
PEG         = Trailing P/E / Growth rate
```

- The absolute value of last year's net income keeps the growth rate meaningful when a company goes from a loss to a profit.
- PEG shows **N/A** when P/E is missing or negative, or growth is zero or negative, since the ratio isn't meaningful there.

## Data model

| | Key | Attributes |
| --- | --- | --- |
| Table `LynchFavorites` | Partition key `ticker` | `name`, `sector`, `industry`, `added_at` |
| GSI `sector-index` | Partition key `sector`, sort key `ticker` | All (projection `ALL`) |

The GSI turns "show my Technology favorites" into a DynamoDB **Query** that reads only Technology items, instead of a **Scan** that reads the whole table. Metrics aren't stored because they change daily; they're fetched live when favorites are listed.

## Running tests

**Backend (34 tests):**

```bash
cd backend
pytest -v
```

These cover the growth rate and PEG math, edge cases (zero or negative growth, losses, missing P/E), malformed and unknown tickers, the API's 200 and 404 responses, the DynamoDB table and GSI, filtering by sector, and adding and removing favorites. yfinance is mocked and DynamoDB is faked with moto, so they run offline with no AWS account.

**Frontend (12 tests):**

```bash
cd frontend
npm test
```

These cover number formatting, the Lynch verdict, and the main user flows against a mocked backend: searching, the error pop-up, favoriting and removing a stock, and filtering by industry.

## Roadmap

Features were prioritized by level of effort vs. benefit to users:

- [x] Favorite stocks, stored in DynamoDB with sector (GSI on sector)
- [x] Favorites list with metrics and a filter by sector
- [ ] News for the selected ticker
- [ ] Login and per-user favorites
- [ ] In-depth stock page (target prices, earnings dates, peers)

## Disclaimer

yfinance is an open-source tool that uses Yahoo's publicly available APIs. It isn't affiliated with, endorsed, or vetted by Yahoo, Inc. and is intended for research and educational purposes. This app isn't financial advice.
