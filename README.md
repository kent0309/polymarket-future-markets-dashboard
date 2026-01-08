# Polymarket Future Markets Dashboard

A real-time dashboard for tracking upcoming Polymarket prediction markets, focusing on Crypto and Sports categories with intelligent market selection and deep search capabilities.

##  Installation & Setup

### Prerequisites
- Python 3.10 or higher
- pip package manager

### Installation Steps

1. **Clone or download this repository**
```bash
cd "Polymarket Python"
```

2. **Create and activate virtual environment** (recommended)
```bash
python -m venv .venv
.venv\Scripts\activate  # On Windows
# source .venv/bin/activate  # On macOS/Linux
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Run the dashboard**
```bash
streamlit run app.py
```

The dashboard will open automatically in your browser at `http://localhost:8501`

##  API Integration

### Primary API: Gamma Markets API
- **Endpoint**: `https://gamma-api.polymarket.com/markets`
- **Purpose**: Fetches active prediction markets with comprehensive metadata
- **Features Used**:
  - Market pagination with deep search (up to 10 pages, 600+ markets)
  - Real-time price data and market status
  - Expiration date filtering
  - Category-based market discovery

### Optional API: CLOB API
- **File**: `src/clients/clob.py`
- **Status**: Available but not actively used
- **Purpose**: Alternative client for Polymarket's Central Limit Order Book
- **Use Case**: Can be activated for order book data if needed

### Deep Search Strategy
The system implements intelligent pagination:
- **Standard Search**: Processes 10 pages (600 markets) by default
- **Extended Search**: Falls back to newest markets by ID when insufficient future markets found
- **Offset Jumping**: UI controls allow jumping to specific result offsets (increments of 500)
- **Early Termination**: Stops when sufficient future markets are discovered

##  Market Selection Strategy

### Crypto/Sports Categorization Logic

#### **Crypto Market Detection**
Markets are classified as "Crypto" if they contain these keywords:
```
bitcoin, btc, ethereum, eth, crypto, cryptocurrency, blockchain, 
defi, nft, altcoin, token, coin, solana, sol, cardano, ada, 
polygon, matic, chainlink, link, polkadot, dot, avalanche, avax,
dogecoin, doge, shiba, memecoin, web3, dao, yield, staking,
mining, hash, satoshi, wallet, exchange, binance, coinbase,
uniswap, opensea, metamask, ledger, tether, usdt, usdc, stable
```

#### **Sports Market Detection**
Markets are classified as "Sports" if they contain:
```
football, soccer, basketball, baseball, hockey, tennis, golf,
olympics, nfl, nba, mlb, nhl, fifa, uefa, premier league,
championship, playoff, world cup, super bowl, finals, tournament,
match, game, season, player, team, coach, athlete, sport, boxing,
mma, ufc, racing, f1, formula, nascar, cricket, rugby, volleyball
```

### Focus Selection Strategy: "2 Markets Prioritization"

#### **Balanced Representation Approach**
The system implements a sophisticated selection algorithm:

1. **Priority 1: Balanced Categories** (18 Crypto + 2 Sports = 20 total)
   - Ensures both Crypto AND Sports markets are displayed
   - If either category is missing, triggers extended 7-day search
   - Merges results from 48-hour + 7-day timeframes for complete coverage

2. **Priority 2: Urgency-Based Sorting**
   - Markets sorted by `hours_to_close` (ascending)
   - Soonest expiring markets appear first
   - Helps users focus on time-sensitive opportunities

3. **Priority 3: Quality Filtering**
   - Only markets with valid price data
   - Only future markets (expiring after current date)
   - Excludes resolved or expired markets

#### **Why "Focus on 2 Sports Markets"?**
- **Diversity**: Ensures the dashboard isn't crypto-dominated
- **User Interest**: Sports markets often have broader appeal
- **Time Sensitivity**: Sports events have fixed schedules, making timing crucial
- **Balance**: 90% Crypto + 10% Sports provides comprehensive coverage while maintaining focus

## 🔍 Filter Rules & Definitions

### Market Timing Filters

#### **48-Hour Close Window**
```python
hours_to_close <= 48 and hours_to_close > 0
```
- **Definition**: Markets expiring within the next 48 hours
- **Purpose**: Identifies time-sensitive trading opportunities
- **Logic**: Current time to market end_date_iso calculation

#### **7-Day Extended Search**
```python
hours_to_close <= 168 and hours_to_close > 0  # 168 = 7 * 24
```
- **Trigger**: Activated when insufficient markets found in 48h window
- **Purpose**: Ensures minimum market count for dashboard population
- **Fallback Strategy**: Combines 48h + 7d results for balanced representation

### Price & Market Status Filters

#### **Missing Price Definition**
Markets are considered to have "missing prices" if ANY of these conditions are true:
```python
# Invalid price conditions
not market.tokens or len(market.tokens) == 0  # No tokens
any(token.price is None for token in market.tokens)  # Null prices
any(token.price <= 0 for token in market.tokens)  # Zero/negative prices
any(token.price >= 1 for token in market.tokens)  # Invalid probability (>100%)
```

#### **Valid Market Requirements**
 **Must Have:**
- Active status (not resolved/closed)
- Future expiration date (`end_date_iso` > current time)
- Valid token price data (0 < price < 1)
- Non-empty market description

 **Automatically Excluded:**
- Resolved markets
- Expired markets (negative `hours_to_close`)
- Markets without price data
- Markets with corrupted token information

### Category Balance Logic

#### **Insufficient Category Handling**
```python
if crypto_count == 0 or sports_count == 0:
    # Trigger 7-day extended search
    extended_results = search_7_day_window()
    merged_results = merge_unique_markets(original, extended)
    return rebalance_categories(merged_results)
```

#### **Final Output Guarantee**
The system ensures:
- Minimum 2 Sports markets (when available)
- Maximum 20 total markets displayed
- Balanced representation across categories
## Dashboard Features

### Market Display
- **Time Remaining**: Live countdown to market expiration
- **Category Tags**: Visual Crypto/Sports identification  
- **Price Information**: Current token prices and probabilities
- **Market Links**: Direct links to Polymarket for trading

### Search Controls
- **Refresh Data**: Manual market data refresh
- **Search Deeper**: Navigate to different result offsets
- **Jump to Offset**: Direct navigation to specific result ranges

### Status Indicators
- **Future Markets Found**: System successfully found upcoming markets
- **Category Balance**: Shows current Crypto/Sports distribution
- **Time-based Sorting**: Markets ordered by urgency

## Technical Architecture

### Project Structure
```
src/
├── clients/
│   ├── gamma.py      # Primary API client with deep search
│   └── clob.py       # Optional CLOB client
├── core/
│   ├── models.py     # Data models and structures
│   ├── parse.py      # Market data parsing logic
│   ├── filters.py    # Category and time-based filtering
│   └── select_focus.py # Market selection algorithms
└── app.py            # Streamlit dashboard interface
```

### Key Components
- **GammaClient**: Handles API requests with pagination and retry logic
- **MarketRecord**: Data structure for market information
- **FilterEngine**: Applies category, time, and quality filters
- **FocusSelector**: Implements balanced market selection strategy

## 🚦 Usage Examples

### Basic Operation
1. Launch dashboard: `streamlit run app.py`
2. View current future markets (auto-refreshes)
3. Use "Search Deeper" to explore more markets

### Advanced Features
- **Deep Search**: Explore markets beyond the first page
- **Time Prioritization**: Focus on soonest-expiring markets
- **Market Quality**: Only validated markets with proper pricing

## 🛠️ Configuration

### Customizable Parameters
```python
# In src/core/filters.py
MAX_PAGES = 10          # Maximum API pages to search
CRYPTO_TARGET = 18      # Target crypto markets
SPORTS_TARGET = 2       # Target sports markets
HOURS_48 = 48          # Primary time window
HOURS_7_DAYS = 168     # Extended search window
```

## 📊 Market Data Flow

1. **Fetch**: Gamma API retrieves active markets
2. **Parse**: Extract relevant market information
3. **Categorize**: Apply Crypto/Sports classification
4. **Filter**: Apply time and quality filters
5. **Balance**: Ensure category representation
6. **Sort**: Order by expiration time (ascending)
7. **Display**: Show top 20 balanced results

---

**Last Updated**: January 8, 2026  
**Dashboard Status**: ✅ Production Ready  
**API Status**: ✅ Gamma API Active  
**Market Coverage**:  Global Polymarket Integration


