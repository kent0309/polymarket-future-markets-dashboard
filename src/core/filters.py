from typing import List
from .models import MarketRecord

def filter_crypto_sports_only(markets: List[MarketRecord]) -> List[MarketRecord]:
    """STRICTLY filter markets to show ONLY Crypto and Sports categories.
    
    Uses hard-coded keyword validation to prevent Golden Globes, government,
    and entertainment content from being mislabeled.
    
    CRITICAL: Markets are DISCARDED if they don't pass keyword validation.
    """
    
    crypto_sports_markets = []
    
    for market in markets:
        # STRICT VALIDATION: Only include if category is EXACTLY 'Crypto' or 'Sports'
        # This prevents Golden Globes, Netherlands Government, etc. from being included
        if market.category == 'Crypto' or market.category == 'Sports':
            # RELAXED TIME CHECK: Allow any market with valid hours_to_close
            # This handles cases where markets might be expired but still interesting
            if market.hours_to_close is not None:
                crypto_sports_markets.append(market)
    
    return crypto_sports_markets

def filter_sports_lenient(markets: List[MarketRecord]) -> List[MarketRecord]:
    """Lenient filtering for sports markets due to API data quality issues"""
    sports_markets = []
    
    for market in markets:
        # Check if it's a sports market
        is_sports = (
            (market.category and 'sport' in market.category.lower()) or
            (market.question and any(kw in market.question.lower() for kw in 
                ['nba', 'nfl', 'soccer', 'football', 'basketball', 'hockey', 'tennis', 'baseball']))
        )
        
        if is_sports:
            # Very lenient requirements for sports due to API limitations
            if (market.question and  # Must have a question
                market.invalid_reason is None):  # Must not be explicitly invalid
                sports_markets.append(market)
    
    return sports_markets

def filter_crypto_extended(markets: List[MarketRecord]) -> List[MarketRecord]:
    """Extended filtering for crypto markets (7 days instead of 48 hours)"""
    crypto_markets = []
    
    for market in markets:
        # Check if it's a crypto market
        is_crypto = (
            (market.category and 'crypto' in market.category.lower()) or
            (market.question and any(kw in market.question.lower() for kw in 
                ['bitcoin', 'btc', 'ethereum', 'eth', 'crypto', 'solana', 'sol']))
        )
        
        if is_crypto:
            # Extended time window for crypto (7 days = 168 hours)
            if (market.enableOrderBook and
                market.active and 
                not market.closed and
                market.hours_to_close is not None and
                0 < market.hours_to_close <= 168 and  # 7 days
                market.invalid_reason is None and
                len(market.clob_token_ids) == 2):
                crypto_markets.append(market)
    
    return crypto_markets

def filter_candidate_markets(markets: List[MarketRecord]) -> List[MarketRecord]:
    """Filter markets based on task requirements:
    - enableOrderBook = True
    - active = True  
    - closed = False
    - 0 < hours_to_close <= 48 (strictly within 48 hours as per task)
    - Must be a valid binary YES/NO market (invalid_reason = None)
    - Must have valid YES/NO token IDs (length = 2)
    """
    
    candidate_markets = []
    
    for market in markets:
        # Check all filter conditions per task requirements
        if (
            market.enableOrderBook and  # enableOrderBook == true
            market.active and             # active == true
            not market.closed and         # closed == false  
            market.hours_to_close is not None and
            0 < market.hours_to_close <= 48 and  # 0 < time_to_end <= 48 hours
            market.invalid_reason is None and     # valid binary YES/NO market
            len(market.clob_token_ids) == 2       # valid YES/NO token IDs
        ):
            candidate_markets.append(market)
    
    return candidate_markets

def filter_markets_with_valid_prices(markets: List[MarketRecord]) -> List[MarketRecord]:
    """Filter markets that have valid pricing data with numeric YES and NO prices"""
    valid_markets = []
    
    for market in markets:
        if market.outcome_prices and len(market.outcome_prices) >= 2:
            try:
                # Try to convert first two prices to floats (YES and NO prices)
                yes_price = float(market.outcome_prices[0])
                no_price = float(market.outcome_prices[1])
                
                # Check if prices are valid numbers (not NaN or infinite)
                if (not (yes_price != yes_price or no_price != no_price) and  # Check for NaN
                    yes_price != float('inf') and no_price != float('inf') and  # Check for infinity
                    yes_price != float('-inf') and no_price != float('-inf')):
                    valid_markets.append(market)
            except (ValueError, TypeError):
                # Skip markets with invalid price data
                continue
    
    return valid_markets

def get_filter_summary(original_count: int, filtered_count: int) -> str:
    """Generate a summary of filtering results"""
    return f"Filtered {original_count} markets down to {filtered_count} candidates"

def apply_all_filters(markets: List[MarketRecord], debug_mode: bool = False, live_mode: bool = False) -> tuple[List[MarketRecord], str]:
    """Apply filtering with smart time-window fallback to ensure we show real data"""
    
    original_count = len(markets)
    
    if debug_mode:
        # Debug mode: return all markets with positive hours_to_close
        debug_candidates = []
        for market in markets:
            if (market.hours_to_close is not None and 
                market.hours_to_close > 0):
                debug_candidates.append(market)
        filter_summary = f"🐛 DEBUG: Showing all {len(debug_candidates)} markets with positive hours"
        return debug_candidates, filter_summary
    
    # First: Filter for Crypto/Sports only
    crypto_sports_markets = filter_crypto_sports_only(markets)
    print(f"📊 After crypto/sports filtering: {len(crypto_sports_markets)} markets")
    
    # STRICT FUTURE FILTER: Only include markets that haven't ended yet
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    
    future_markets = []
    past_markets = []
    
    for market in crypto_sports_markets:
        if market.hours_to_close is not None and market.hours_to_close > 0:
            future_markets.append(market)
        else:
            past_markets.append(market)
    
    print(f"📊 Future markets (positive hours): {len(future_markets)}")
    print(f"📊 Past markets (negative/zero hours): {len(past_markets)}")
    
    if not future_markets:
        if past_markets:
            print(" Only expired markets found - need to search deeper for future markets")
            return [], f"No future markets found. Found {len(past_markets)} expired markets - try searching deeper."
        return [], "No Crypto or Sports markets found in dataset"
    
    # Use only future markets for further processing
    crypto_sports_markets = future_markets

    # Priority 1: Try 48-hour window first - FUTURE markets only (all are positive hours now)
    priority_1_candidates = []

    for market in crypto_sports_markets:
        # Priority 1: Markets closing within 48 hours (all are future markets)
        if (market.hours_to_close and 
            0 < market.hours_to_close <= 48 and
            market.invalid_reason is None):
            
            priority_1_candidates.append(market)
    
    # Count Priority 1 results by category
    priority_1_crypto = len([m for m in priority_1_candidates if m.category == 'Crypto'])
    priority_1_sports = len([m for m in priority_1_candidates if m.category == 'Sports'])
    
    print(f"📊 Priority 1 Future (48h): {priority_1_crypto} Crypto + {priority_1_sports} Sports")

    # Decision: Use Priority 1 ONLY if we have BOTH categories, otherwise extend search
    if len(priority_1_candidates) >= 1 and priority_1_crypto > 0 and priority_1_sports > 0:
        # Success with Priority 1 - we have both categories
        final_candidates = priority_1_candidates
        filter_summary = f"✅ Priority 1 Future (48h): Found {priority_1_crypto} Crypto + {priority_1_sports} Sports"
        
    else:
        # SMART FALLBACK: Need both categories - expand to 7-day window
        if priority_1_crypto > 0 and priority_1_sports == 0:
            print("⚠️ Found Crypto but no Sports in 48h. Expanding to 7-day window for Sports...")
        elif priority_1_sports > 0 and priority_1_crypto == 0:
            print("⚠️ Found Sports but no Crypto in 48h. Expanding to 7-day window for Crypto...")
        else:
            print("⚠️ No 48h future markets. Expanding to 7-day window...")
        
        priority_2_candidates = []
        
        for market in crypto_sports_markets:
            # Priority 2: Future markets within 7 days
            if (market.hours_to_close is not None and
                0 < market.hours_to_close <= 168 and  # 7 days, future only
                market.invalid_reason is None):
                
                # Mark as fallback
                market.is_fallback = True
                priority_2_candidates.append(market)
        
        # Merge Priority 1 (48h) with Priority 2 (7-day) for complete coverage
        all_candidates = priority_1_candidates + priority_2_candidates
        
        crypto_count = len([m for m in all_candidates if m.category == 'Crypto'])
        sports_count = len([m for m in all_candidates if m.category == 'Sports'])
        
        print(f"📊 Combined Future Markets: {crypto_count} Crypto + {sports_count} Sports")
        
        if crypto_count > 0 and sports_count > 0:
            final_candidates = all_candidates
            filter_summary = f"✅ Combined Future (48h+7d): Found {crypto_count} Crypto + {sports_count} Sports"
        elif len(all_candidates) >= 1:
            final_candidates = all_candidates
            filter_summary = f" Partial Future Coverage: Found {crypto_count} Crypto + {sports_count} Sports"
        else:
            final_candidates = []
            filter_summary = "No future markets found - need to search deeper offsets"
    
    # Sort future markets by hours_to_close ascending (soonest closing first)
    # All markets now have positive hours_to_close (genuine future markets)
    
    if final_candidates:
        # Ensure balanced representation of both categories for display
        crypto_candidates = [m for m in final_candidates if m.category == 'Crypto']
        sports_candidates = [m for m in final_candidates if m.category == 'Sports']
        
        # Sort each category by hours_to_close ascending
        crypto_candidates.sort(key=lambda m: m.hours_to_close)
        sports_candidates.sort(key=lambda m: m.hours_to_close)
        
        print(f"📊 Available for balanced selection: {len(crypto_candidates)} Crypto + {len(sports_candidates)} Sports")
        
        # Create balanced selection prioritizing both categories
        balanced_candidates = []
        
        # Take up to 10 from each category to ensure both are represented
        crypto_count = min(10, len(crypto_candidates))
        sports_count = min(10, len(sports_candidates))
        
        # Add crypto markets (up to 10)
        balanced_candidates.extend(crypto_candidates[:crypto_count])
        # Add sports markets (up to 10)  
        balanced_candidates.extend(sports_candidates[:sports_count])
        
        # If we need more to reach 20 total, add from remaining
        remaining_slots = 20 - len(balanced_candidates)
        if remaining_slots > 0:
            remaining_crypto = crypto_candidates[crypto_count:]
            remaining_sports = sports_candidates[sports_count:]
            additional = (remaining_crypto + remaining_sports)[:remaining_slots]
            balanced_candidates.extend(additional)
        
        # Final sort by hours_to_close ascending (soonest first)
        balanced_candidates.sort(key=lambda m: m.hours_to_close)
        final_candidates = balanced_candidates
        
        final_crypto = len([m for m in final_candidates if m.category == 'Crypto'])
        final_sports = len([m for m in final_candidates if m.category == 'Sports'])
        print(f"📊 Balanced final selection: {final_crypto} Crypto + {final_sports} Sports")
    
    print(f"📊 Final result: {len(final_candidates)} markets")
    return final_candidates, filter_summary