from typing import List, Optional
from .models import MarketRecord
import random

def find_crypto_market(markets: List[MarketRecord]) -> Optional[MarketRecord]:
    """Find Crypto market using keyword matching - picks closest to 48h deadline"""
    crypto_keywords = [
        # Core crypto terms
        'crypto', 'bitcoin', 'btc', 'ethereum', 'eth', 'solana', 'sol', 'price', 'token', 'coin',
        # Major cryptocurrencies
        'dogecoin', 'doge', 'cardano', 'ada', 'bnb', 'avax', 'matic', 'dot', 'link',
        'xrp', 'ltc', 'bch', 'atom', 'algo', 'icp', 'near', 'ftm', 'sand', 'mana',
        # Crypto terms
        'blockchain', 'defi', 'nft', 'web3', 'metaverse', 'dao', 'yield', 'staking'
    ]
    matching_markets = []
    
    for market in markets:
        found_match = False
        
        # Check category field
        if market.category:
            category_lower = market.category.lower()
            for keyword in crypto_keywords:
                if keyword in category_lower:
                    matching_markets.append(market)
                    found_match = True
                    break
        
        # Check question field if no match in category
        if not found_match and market.question:
            question_lower = market.question.lower()
            for keyword in crypto_keywords:
                if keyword in question_lower:
                    matching_markets.append(market)
                    found_match = True
                    break
        
        # Check tags if still no match
        if not found_match and market.tags:
            for tag in market.tags:
                tag_lower = tag.lower()
                for keyword in crypto_keywords:
                    if keyword in tag_lower:
                        matching_markets.append(market)
                        found_match = True
                        break
                if found_match:
                    break
    
    # STRICT 48-hour filtering - NO fallbacks allowed per task requirements
    if matching_markets:
        # Only consider markets that close within 48 hours (positive hours <= 48)
        valid_markets = [
            m for m in matching_markets 
            if (m.hours_to_close is not None and 
                0 < m.hours_to_close <= 48 and  # STRICT: must be within 48h
                m.active and not m.closed and  # Task requirement: active==true, closed==false
                m.enable_order_book)  # Task requirement: enableOrderBook==true
        ]
        
        if valid_markets:
            # Pick the one closest to current time (soonest to close)
            return min(valid_markets, key=lambda m: m.hours_to_close)
        else:
            # NO FALLBACKS - task requires strict 48h compliance
            return None
    
    return None

def find_sports_market(markets: List[MarketRecord]) -> Optional[MarketRecord]:
    """Find Sports market using precise keyword matching - picks closest to 48h deadline"""
    sports_keywords = [
        # Professional leagues (with word boundaries)
        ' nba ', ' nfl ', ' mlb ', ' nhl ', ' ufc ', ' mls ', ' fifa ',
        'nba ', 'nfl ', 'mlb ', 'nhl ', 'ufc ', 'mls ', 'fifa ',
        ' nba', ' nfl', ' mlb', ' nhl', ' ufc', ' mls', ' fifa',
        # League names
        'premier league', 'champions league', 'europa league', 'la liga', 'serie a',
        # Specific sports with boundaries
        ' basketball ', ' football ', ' baseball ', ' hockey ', ' tennis ', 
        ' golf ', ' boxing ', ' mma ', ' soccer ', ' darts ',
        'basketball ', 'football ', 'baseball ', 'hockey ', 'tennis ', 
        'golf ', 'boxing ', 'mma ', 'soccer ', 'darts ',
        # Sports patterns (team vs team)
        ' vs. ', ' vs ', ' v ', 
        # Sports events
        'super bowl', 'world cup', ' playoffs', 'championship', 'olympics',
        'march madness', 'ncaa tournament', 'world series', 'stanley cup',
        'pdc world', 'world darts', 'darts championship',
        # College sports and team names
        'college football', 'college basketball', ' ncaa ', 'antelopes', 'broncos',
        'highlanders', 'warriors', 'cardinals', 'cowboys',
        # Football/Soccer clubs (UK)
        ' fc', ' fc ', 'athletic', 'rovers', 'united', 'city', 'wednesday',
        'charlton', 'portsmouth', 'blackburn', 'sheffield',
        # Professional team names
        'los angeles lakers', 'golden state warriors', 'boston celtics',
        'new england patriots', 'dallas cowboys', 'green bay packers',
        'real madrid', 'barcelona', 'manchester united', 'liverpool',
        # Sports-specific actions and terms
        'touchdown', 'goal scored', 'home run', 'knockout', 'slam dunk',
        'grand canyon', 'boise state', 'brisbane', 'hijikata', 'shnaider'
    ]
    matching_markets = []
    
    for market in markets:
        found_match = False
        
        # Check category field
        if market.category:
            category_lower = market.category.lower()
            for keyword in sports_keywords:
                if keyword in category_lower:
                    matching_markets.append(market)
                    found_match = True
                    break
        
        # Check question field if no match in category
        if not found_match and market.question:
            question_lower = market.question.lower()
            for keyword in sports_keywords:
                if keyword in question_lower:
                    matching_markets.append(market)
                    found_match = True
                    break
        
        # Check tags if still no match
        if not found_match and market.tags:
            for tag in market.tags:
                tag_lower = tag.lower()
                for keyword in sports_keywords:
                    if keyword in tag_lower:
                        matching_markets.append(market)
                        found_match = True
                        break
                if found_match:
                    break
    
    # STRICT 48-hour filtering - NO fallbacks allowed per task requirements
    if matching_markets:
        # Only consider markets that close within 48 hours (positive hours <= 48)
        valid_markets = [
            m for m in matching_markets 
            if (m.hours_to_close is not None and 
                0 < m.hours_to_close <= 48 and  # STRICT: must be within 48h
                m.active and not m.closed and  # Task requirement: active==true, closed==false
                m.enable_order_book)  # Task requirement: enableOrderBook==true
        ]
        
        if valid_markets:
            # Pick the one closest to current time (soonest to close)
            return min(valid_markets, key=lambda m: m.hours_to_close)
        else:
            # NO FALLBACKS - task requires strict 48h compliance
            return None
def find_sports_market_fallback(markets: List[MarketRecord]) -> Optional[MarketRecord]:
    """Fallback search for sports markets using broader question string analysis"""
    # Broader sports-related terms for fallback search with word boundaries
    fallback_keywords = [
        # Sports leagues and events with boundaries
        ' nba ', ' nfl ', ' mlb ', ' nhl ', ' ufc ', ' mls ', ' fifa ',
        'super bowl', 'world cup', ' playoffs', 'olympics', 'championship game',
        'premier league', 'champions league', 'europa league',
        # Specific sports terms with boundaries  
        ' basketball ', ' football game', ' baseball ', ' hockey ', ' tennis ', 
        ' golf ', ' boxing ', ' mma ', 'march madness',
        'touchdown', 'home run', 'knockout', 'goal scored', 'slam dunk'
    ]
    
    fallback_matches = []
    
    for market in markets:
        if market.question:
            question_lower = market.question.lower()
            for keyword in fallback_keywords:
                if keyword in question_lower:
                    fallback_matches.append(market)
                    break
    
    if fallback_matches:
        # Filter for positive hours and pick the soonest closing
        valid_fallbacks = [
            m for m in fallback_matches
            if m.hours_to_close is not None and m.hours_to_close > 0
        ]
        if valid_fallbacks:
            return min(valid_fallbacks, key=lambda m: m.hours_to_close)
        else:
            return fallback_matches[0]
    
    return None

def find_market_by_category(markets: List[MarketRecord], category_keywords: List[str]) -> Optional[MarketRecord]:
    """Find the first market matching any of the specified category keywords"""
    
    # Convert all keywords to lowercase
    keywords_lower = [keyword.lower() for keyword in category_keywords]
    
    for market in markets:
        # Check category field
        if market.category:
            category_lower = market.category.lower()
            for keyword in keywords_lower:
                if keyword in category_lower:
                    return market
        
        # Check question text
        question_lower = market.question.lower()
        for keyword in keywords_lower:
            if keyword in question_lower:
                return market
        
        # Check tags
        if market.tags:
            for tag in market.tags:
                tag_lower = tag.lower()
                for keyword in keywords_lower:
                    if keyword in tag_lower:
                        return market
    
    return None

def select_focus_markets(markets, live_mode: bool = False):
    """Ensure focus_markets contains exactly one Crypto and one Sports market.
    Prioritize earliest closing markets from expanded candidate pool.
    """
    crypto_pick = None
    sports_pick = None
    
    # Filter out None values before processing
    valid_markets = [m for m in markets if m is not None]
    
    # Enhanced crypto detection keywords (simplified since we now have proper category detection)
    crypto_keywords = [
        'crypto', 'bitcoin', 'btc', 'ethereum', 'eth', 'token', 'coin',
        'solana', 'sol', 'dogecoin', 'blockchain', 'defi', 'price'
    ]
    
    # Enhanced sports detection keywords (simplified since we now have proper category detection)
    sports_keywords = [
        'sport', 'nba', 'nfl', 'nhl', 'mlb', 'ufc', 'basketball',
        'football', 'soccer', 'baseball', 'hockey', 'tennis', 'golf',
        'championship', 'tournament', 'playoff', 'game', 'match'
    ]
    
    # Separate markets by category with enhanced detection
    crypto_markets = []
    sports_markets = []
    
    for m in valid_markets:
        if not hasattr(m, 'question') or not hasattr(m, 'category'):
            continue
            
        question = (m.question or '').lower()
        category = (m.category or '').lower()
        
        # Use the intelligent category detection from parsing
        if m.category == 'Crypto':
            crypto_markets.append(m)
        elif m.category == 'Sports':
            sports_markets.append(m)
    
    # Sort by soonest closing time (ascending hours_to_close) - soonest first
    def sort_by_soonest_closing(market):
        # Only consider positive hours_to_close (exclude expired markets)
        if market.hours_to_close and market.hours_to_close > 0:
            return market.hours_to_close  # Ascending order - soonest first
        else:
            return 999999  # Push expired/invalid to end
    
    crypto_markets.sort(key=sort_by_soonest_closing)
    sports_markets.sort(key=sort_by_soonest_closing)
    
    # Select best crypto market (only if actually exists)
    for market in crypto_markets:
        if (market.question and market.question.strip() and 
            market.category == 'Crypto'):  # Double-check it's really crypto
            crypto_pick = market
            break
    
    # Select best sports market (only if actually exists)
    for market in sports_markets:
        if (market.question and market.question.strip() and
            market.category == 'Sports'):  # Double-check it's really sports
            sports_pick = market
            break
    
    # Task requirement: Return exactly 1 Crypto + 1 Sports (Focus=2)
    focus_markets = []
    
    if crypto_pick is not None:
        focus_markets.append(crypto_pick)
    
    if sports_pick is not None:
        focus_markets.append(sports_pick)
    
    return focus_markets

def get_focus_summary(focus_markets: List[MarketRecord]) -> str:
    """Generate summary of selected focus markets - Task requires Focus=2 (1 Crypto + 1 Sports)"""
    # Filter out None values with safety checks
    valid_markets = [m for m in focus_markets if m is not None]
    
    if not valid_markets:
        return "Focus=2 requirement: 0 Crypto + 0 Sports found (no markets within criteria)"
    
    # Count crypto and sports markets using the proper category detection
    crypto_count = 0
    sports_count = 0
    extended_window = False
    
    for market in valid_markets:
        # Check if extended window was used (>48 hours)
        if market.hours_to_close and market.hours_to_close > 48:
            extended_window = True
        
        # STRICT: Only count if category is exactly 'Crypto' or 'Sports'
        if market.category == 'Crypto':
            crypto_count += 1
        elif market.category == 'Sports':
            sports_count += 1
    
    # Format as per Focus=2 requirement with proper validation
    if crypto_count == 0 and sports_count == 0:
        result = "Focus=2: No real Crypto or Sports markets found (strict filtering applied)"
    elif crypto_count == 0:
        result = f"Focus=2: 0 Crypto + {sports_count} Sports (No real Crypto markets found)"
    elif sports_count == 0:
        result = f"Focus=2: {crypto_count} Crypto + 0 Sports (No real Sports markets found)"
    else:
        result = f"Focus=2: {crypto_count} Crypto + {sports_count} Sports"
    
    if extended_window:
        result += " (Extended window used - no markets within 48h)"
    
    return result