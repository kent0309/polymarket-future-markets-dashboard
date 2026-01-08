import json
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime, timezone
from dateutil import parser as date_parser
from .models import MarketRecord

def safe_parse_json_list(json_data) -> List[str]:
    """Safely parse JSON data into a list, handling various edge cases including JSON strings"""
    if json_data is None:
        return []
    
    try:
        # Handle JSON string case (as mentioned in task requirements)
        if isinstance(json_data, str):
            # Try to parse as JSON string first
            if json_data.strip().startswith('[') or json_data.strip().startswith('"'):
                parsed = json.loads(json_data)
                if isinstance(parsed, list):
                    return [str(item) for item in parsed]
                else:
                    return [str(parsed)]
            else:
                # If it's a comma-separated string (like sports tags), split it
                if ',' in json_data:
                    return [item.strip() for item in json_data.split(',') if item.strip()]
                else:
                    # If it's a plain string, return as single item
                    return [json_data] if json_data.strip() else []
        elif isinstance(json_data, list):
            return [str(item) for item in json_data]
        else:
            return [str(json_data)] if json_data else []
    except (json.JSONDecodeError, TypeError, AttributeError):
        # If JSON parsing fails, treat as plain string
        if isinstance(json_data, str) and json_data.strip():
            return [json_data]
        return []

def extract_yes_no_tokens(clob_token_ids: List[str]) -> Tuple[Optional[str], Optional[str]]:
    """Extract YES and NO token IDs from the list (first = YES, second = NO)"""
    if len(clob_token_ids) >= 2:
        return clob_token_ids[0], clob_token_ids[1]
    elif len(clob_token_ids) == 1:
        return clob_token_ids[0], None
    else:
        return None, None

def is_binary_yes_no_market(outcomes: List[str]) -> Tuple[bool, Optional[str]]:
    """Check if a market is a binary YES/NO market with enhanced validation
    
    Returns:
        Tuple of (is_valid, invalid_reason)
    """
    if len(outcomes) != 2:
        return False, f'Not binary: has {len(outcomes)} outcomes instead of 2'
    
    # Check if outcomes are roughly Yes/No (case insensitive)
    outcomes_lower = [outcome.lower().strip() for outcome in outcomes]
    
    # Enhanced YES/NO variants detection
    yes_variants = ['yes', 'y', 'true', '1', 'win', 'will', 'happen']
    no_variants = ['no', 'n', 'false', '0', 'lose', 'will not', 'won\'t']
    
    has_yes = any(any(variant in outcome for variant in yes_variants) for outcome in outcomes_lower)
    has_no = any(any(variant in outcome for variant in no_variants) for outcome in outcomes_lower)
    
    # More flexible: if we have exactly 2 outcomes, assume binary even if not perfect Yes/No
    if has_yes and has_no:
        return True, None
    elif len(outcomes) == 2:
        # Accept as binary even if not perfect Yes/No detection
        return True, None
    else:
        return False, f'Outcomes not recognizable as YES/NO: {outcomes}'


def get_actual_category(raw_market: Dict[str, Any]) -> str:
    """Hard-coded keyword validation to prevent mislabeling of entertainment/politics as Crypto/Sports.
    
    Uses strict content-based validation with explicit exclusions.
    """
    # Get data from multiple sources
    question = (raw_market.get('question') or '').lower()
    category = (raw_market.get('category') or '').lower()
    tags = raw_market.get('tags', [])
    if isinstance(tags, str):
        tags = tags.lower()
    elif isinstance(tags, list):
        tags = ' '.join([str(tag).lower() for tag in tags])
    else:
        tags = ''
    
    # Combined text for validation
    all_text = f'{question} {category} {tags}'
    
    # EXPLICIT EXCLUSIONS - These MUST be labeled as Entertainment/Politics
    entertainment_exclusions = [
        'golden globes', 'best actor', 'best actress', 'emmys', 'emmy', 'oscar', 'oscars',
        'grammy', 'grammys', 'academy awards', 'bafta', 'cannes', 'film festival',
        'movie', 'movies', 'film', 'films', 'hollywood', 'celebrity', 'actor', 'actress',
        'director', 'producer', 'entertainment', 'award show', 'red carpet', 'nominee',
        'nomination', 'winner of the', 'best picture', 'best director', 'soundtrack'
    ]
    
    politics_exclusions = [
        'government', 'election', 'president', 'prime minister', 'minister', 'parliament',
        'congress', 'senate', 'voting', 'campaign', 'political', 'politics', 'policy',
        'netherlands', 'germany', 'france', 'uk government', 'us government', 'cabinet',
        'legislative', 'executive', 'judicial', 'democracy', 'republican', 'democrat'
    ]
    
    # Check for explicit exclusions FIRST
    for exclusion in entertainment_exclusions:
        if exclusion in all_text:
            return 'Entertainment'
    
    for exclusion in politics_exclusions:
        if exclusion in all_text:
            return 'Politics'
    
    # CRYPTO HARD-CODED KEYWORDS - Relaxed but still strict
    crypto_keywords = [
        'btc', 'eth', 'sol', 'crypto', 'bitcoin', 'ethereum', 'coinbase', 'price of',
        'market cap', 'solana', 'dogecoin', 'cardano', 'polkadot', 'chainlink', 'avalanche',
        'cryptocurrency', 'blockchain', 'defi', 'crypto price', 'bitcoin price',
        'ethereum price', 'crypto market', 'bitcoin market', 'crypto trading', 'binance'
    ]
    
    # SPORTS HARD-CODED KEYWORDS - Relaxed but still strict
    sports_keywords = [
        'nba', 'nfl', 'ufc', 'soccer', 'fifa', 'football', 'basketball', 
        'tennis', 'winner', 'bowl', 'championship', 'mlb', 'nhl', 'mls', 'pga',
        'super bowl', 'world cup', 'champions league', 'olympics', 'nba finals',
        'world series', 'stanley cup', 'march madness', 'ncaa', 'boxing match',
        'ufc fight', 'tennis match', 'golf tournament', 'basketball game',
        'football game', 'soccer game', 'baseball game', 'hockey game', 'premier league'
    ]
    
    # Check for CRYPTO keywords (exact matches with whitespace boundaries to prevent false positives)
    import re
    for keyword in crypto_keywords:
        # Look for keyword surrounded by word boundaries or start/end of string
        # This prevents false matches like 'nfl' in 'inflation'
        if ((' ' + keyword + ' ') in (' ' + all_text + ' ') or
            all_text.startswith(keyword + ' ') or
            all_text.endswith(' ' + keyword) or
            all_text == keyword):
            return 'Crypto'
    
    # Check for SPORTS keywords (exact matches with whitespace boundaries) 
    for keyword in sports_keywords:
        # Look for keyword surrounded by word boundaries or start/end of string
        # This prevents 'nfl' from matching inside 'inflation'
        if ((' ' + keyword + ' ') in (' ' + all_text + ' ') or
            all_text.startswith(keyword + ' ') or
            all_text.endswith(' ' + keyword) or
            all_text == keyword):
            return 'Sports'
    
    # If no match and no explicit exclusion, it's Other
    return 'Other'

def detect_market_category(raw_market: Dict[str, Any]) -> str:
    """Wrapper for backward compatibility"""
    return get_actual_category(raw_market)

def calculate_hours_to_close(end_date_iso: str) -> Optional[float]:
    """Calculate hours remaining until market closes using UTC for accurate comparison"""
    if not end_date_iso:
        return None
    
    try:
        # Parse the end date
        end_date = date_parser.parse(end_date_iso)
        
        # Use UTC time for 100% accurate comparison with API timestamps
        now = datetime.now(timezone.utc)
        
        # Ensure end_date is timezone-aware, convert to UTC if needed
        if end_date.tzinfo is None:
            # Assume UTC if no timezone info
            end_date = end_date.replace(tzinfo=timezone.utc)
        else:
            # Convert to UTC
            end_date = end_date.astimezone(timezone.utc)
        
        # Calculate difference in hours
        time_diff = end_date - now
        hours_remaining = time_diff.total_seconds() / 3600
        
        return hours_remaining
    except (ValueError, TypeError, AttributeError):
        return None

def parse_market_data(raw_market: Dict[str, Any]) -> MarketRecord:
    """Parse raw market data from API into MarketRecord with enhanced validation"""
    
    # Parse JSON strings/data for outcomes, token IDs and prices with enhanced error handling
    outcomes_raw = raw_market.get('outcomes', [])
    clob_token_ids_raw = raw_market.get('clobTokenIds', '[]')
    outcome_prices_raw = raw_market.get('outcomePrices', '[]')
    
    outcomes = safe_parse_json_list(outcomes_raw)
    clob_token_ids = safe_parse_json_list(clob_token_ids_raw)
    outcome_prices = safe_parse_json_list(outcome_prices_raw)
    
    # Validate if this is a binary YES/NO market
    is_valid, invalid_reason = is_binary_yes_no_market(outcomes)
    
    # Additional validation: must have exactly 2 token IDs
    if is_valid and len(clob_token_ids) != 2:
        is_valid = False
        invalid_reason = f'Invalid token IDs: expected 2, got {len(clob_token_ids)}'
    
    # Extract YES/NO token IDs
    yes_token_id, no_token_id = extract_yes_no_tokens(clob_token_ids)
    
    # Extract YES/NO prices
    yes_price = None
    no_price = None
    if len(outcome_prices) >= 2:
        try:
            yes_price = float(outcome_prices[0])
            no_price = float(outcome_prices[1])
        except (ValueError, TypeError):
            # Prices are invalid, but don't mark entire market as invalid
            pass
    
    # Calculate hours to close using full timestamp (endDate), not just date (endDateIso)
    end_date = raw_market.get('endDate', '')
    hours_to_close = calculate_hours_to_close(end_date)
    
    # Use hard-coded keyword validation to get actual category
    actual_category = get_actual_category(raw_market)
    
    # Create MarketRecord
    market_record = MarketRecord(
        id=raw_market.get('conditionId', ''),
        slug=raw_market.get('slug'),  # Added slug field
        question=raw_market.get('question', ''),
        active=raw_market.get('active', False),
        closed=raw_market.get('closed', False),
        enableOrderBook=raw_market.get('enableOrderBook', False),
        outcomes=outcomes,
        clob_token_ids=clob_token_ids,
        outcome_prices=outcome_prices,
        yes_token_id=yes_token_id,
        no_token_id=no_token_id,
        endDate=end_date,
        hours_to_close=hours_to_close,
        category=actual_category,
        volume=raw_market.get('volume'),
        liquidity=raw_market.get('liquidity'),
        description=raw_market.get('description'),
        tags=safe_parse_json_list(raw_market.get('tags')) if raw_market.get('tags') else None,
        invalid_reason=invalid_reason,
        yes_price=yes_price,
        no_price=no_price,
        is_fallback=False  # Will be set to True during filtering if using 7-day fallback
    )
    
    return market_record

def parse_markets(raw_markets: List[Dict[str, Any]]) -> List[MarketRecord]:
    """Parse a list of raw market data into MarketRecord objects"""
    parsed_markets = []
    
    for raw_market in raw_markets:
        try:
            market_record = parse_market_data(raw_market)
            parsed_markets.append(market_record)
        except Exception as e:
            print(f"Error parsing market {raw_market.get('conditionId', 'unknown')}: {e}")
            continue
    
    return parsed_markets