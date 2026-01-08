import requests
import json
from typing import List, Dict, Any
import time

class GammaClient:
    """Client for fetching real-time data from the Gamma API (Polymarket)"""
    
    BASE_URL = "https://gamma-api.polymarket.com"
    
    def __init__(self):
        self.session = requests.Session()
        self.session.timeout = 30
        self.session.headers.update({
            "User-Agent": "Polymarket-Python-Client/1.0"
        })
    
    def fetch_markets(self, limit: int = 100, start_offset: int = 0) -> List[Dict[str, Any]]:
        """Fetch active markets with DEEP SEARCH to find real Crypto/Sports markets
        
        Implements deep search across multiple pages to ensure we find actual
        Crypto and Sports markets, not just political/entertainment content.
        
        Args:
            limit: Maximum number of markets to fetch per page (default: 100)
            start_offset: Starting offset for deep page jumps (default: 0)
        """
        if start_offset > 0:
            print(f"🔍 Starting DEEP SEARCH with offset {start_offset} for future markets...")
        else:
            print("🔍 Starting DEEP SEARCH for real Crypto/Sports markets...")
        all_markets = []
        
        # Strategy 1: Deep search through active markets with pagination
        active_markets = self._fetch_active_markets_deep_search(page_size=min(limit, 200), start_offset=start_offset)
        all_markets.extend(active_markets)
        print(f"📊 Active markets from deep search: {len(active_markets)}")
        
        # Strategy 2: If offset is 0 and we don't find future markets, try newest markets by ID
        if start_offset == 0 and len(all_markets) > 0:
            # Quick check if we got future markets (check first few for endDate > now)
            from datetime import datetime, timezone
            now = datetime.now(timezone.utc)
            
            future_count = 0
            for market in all_markets[:20]:  # Check first 20 markets
                end_date_str = market.get('endDate', '')
                if end_date_str:
                    try:
                        from dateutil import parser as date_parser
                        end_date = date_parser.parse(end_date_str)
                        if end_date.tzinfo is None:
                            end_date = end_date.replace(tzinfo=timezone.utc)
                        else:
                            end_date = end_date.astimezone(timezone.utc)
                        
                        if end_date > now:
                            future_count += 1
                    except:
                        pass
            
            if future_count == 0:
                print("🔄 No future markets found, trying newest markets by ID...")
                newest_markets = self.fetch_newest_markets()
                existing_ids = {m.get('id') or m.get('conditionId') for m in all_markets}
                new_markets = [m for m in newest_markets if (m.get('id') or m.get('conditionId')) not in existing_ids]
                all_markets.extend(new_markets[:300])
                print(f"📊 Added {len(new_markets[:300])} newest markets")
        
        # Strategy 3: Fallback to events endpoint for additional coverage if needed
        elif len(all_markets) < 50:  # If we don't have enough, get more
            events_markets = self._fetch_from_events()
            existing_ids = {m.get('id') or m.get('conditionId') for m in all_markets}
            new_events = [m for m in events_markets if (m.get('id') or m.get('conditionId')) not in existing_ids]
            all_markets.extend(new_events[:500])  # Take up to 500 more
            print(f"📊 Additional from events: {len(new_events[:500])}")
        
        print(f"🎯 Total markets collected: {len(all_markets)}")
        
        return all_markets
    
    def _fetch_active_markets_deep_search(self, page_size: int = 200, start_offset: int = 0) -> List[Dict[str, Any]]:
        """Fetch active markets with pagination, prioritizing soonest closing
        
        Args:
            page_size: Number of markets per page
            start_offset: Starting offset for deep page jumps to find future markets
        """
        if start_offset >= 2000:
            print(f"🚀 DEEP PAGE JUMP: Starting at offset {start_offset} to find future markets...")
        else:
            print(f"📄 Starting deep search from offset {start_offset}...")
            
        markets = []
        max_pages = 10  # Increased to search deeper
        crypto_found = False
        sports_found = False
        
        for page in range(max_pages):
            offset = start_offset + (page * page_size)
            print(f"📄 Fetching page {page + 1} (offset: {offset})...")
            
            try:
                # Query parameters for active, soonest-closing markets
                params = {
                    "limit": page_size,
                    "offset": offset,
                    "active": "true",
                    "closed": "false",
                    "order": "endDate",
                    "ascending": "true"  # Soonest closing first (ascending order)
                }
                
                response = self.session.get(f"{self.BASE_URL}/markets", params=params)
                
                if response.status_code != 200:
                    print(f"❌ API error on page {page + 1}: {response.status_code}")
                    break
                
                data = response.json()
                if isinstance(data, list):
                    page_markets = data
                elif isinstance(data, dict) and 'data' in data:
                    page_markets = data['data']
                else:
                    print(f"⚠️ Unexpected data format on page {page + 1}")
                    break
                
                if not page_markets:
                    print(f"📄 No more markets on page {page + 1}")
                    break
                
                markets.extend(page_markets)
                print(f"   ✅ Added {len(page_markets)} markets from page {page + 1}")
                
                # Check dates to see if we're finding future markets
                if page_markets:
                    first_market_date = page_markets[0].get('endDate', '')
                    print(f"      First market ends: {first_market_date}")
                
                # Check if we have potential Focus=2 candidates
                page_crypto = any(self._is_crypto_market(m) for m in page_markets)
                page_sports = any(self._is_sports_market(m) for m in page_markets)
                
                if page_crypto:
                    crypto_found = True
                if page_sports:
                    sports_found = True
                
                # Continue searching all pages to maximize real crypto/sports content
                print(f"      Crypto: {crypto_found}, Sports: {sports_found}")
                
                # Only stop early if we have BOTH types AND sufficient quantity
                if crypto_found and sports_found and len(markets) >= 600:
                    print(f"🎯 Found BOTH crypto and sports content with {len(markets)} markets, stopping search")
                    break
                
                # Small delay to be respectful to API
                time.sleep(0.1)
                
            except Exception as e:
                print(f"❌ Error fetching page {page + 1}: {str(e)}")
                break
        
        print(f"🔍 Deep search complete: {len(markets)} markets, Crypto: {crypto_found}, Sports: {sports_found}")
        return markets
    
    def fetch_newest_markets(self) -> List[Dict[str, Any]]:
        """Fetch newest markets by ID (descending) to find recently created future markets"""
        print("🆕 Searching for NEWEST markets by ID...")
        
        try:
            # Change to order by ID descending to get newest markets
            params = {
                'limit': 500,
                'offset': 0,
                'order': 'id',
                'ascending': 'false',  # Get newest IDs first
                'active': 'true',
                'closed': 'false'
            }
            
            response = self.session.get(f"{self.BASE_URL}/markets", params=params)
            
            if response.status_code == 200:
                data = response.json()
                markets = data.get('data', []) if isinstance(data, dict) else data
                print(f"📊 Found {len(markets)} newest markets")
                
                if markets:
                    first_market_date = markets[0].get('endDate', '')
                    print(f"   Newest market ends: {first_market_date}")
                
                return markets
            else:
                print(f"❌ Failed to fetch newest markets: {response.status_code}")
                return []
                
        except Exception as e:
            print(f"❌ Error fetching newest markets: {e}")
            return []
    
    def _is_crypto_market(self, market: Dict[str, Any]) -> bool:
        """Quick check if market is crypto-related - MATCHES STRICT PARSING LOGIC"""
        question = (market.get('question', '') or '').lower()
        
        # Use SAME keywords as parse.py for consistency
        crypto_keywords = [
            'btc', 'eth', 'sol', 'crypto', 'bitcoin', 'ethereum', 'coinbase', 'price of',
            'market cap', 'solana', 'dogecoin', 'cardano', 'polkadot', 'chainlink', 'avalanche',
            'cryptocurrency', 'blockchain', 'defi', 'crypto price', 'bitcoin price',
            'ethereum price', 'crypto market', 'bitcoin market', 'crypto trading', 'binance'
        ]
        
        # STRICT: Must contain exact crypto keyword with whitespace boundaries (no false positives)
        for keyword in crypto_keywords:
            # Use whitespace boundary check to prevent false matches
            if ((' ' + keyword + ' ') in (' ' + question + ' ') or
                question.startswith(keyword + ' ') or
                question.endswith(' ' + keyword) or
                question == keyword):
                return True
        return False
    
    def _is_sports_market(self, market: Dict[str, Any]) -> bool:
        """Quick check if market is sports-related - MATCHES STRICT PARSING LOGIC"""
        question = (market.get('question', '') or '').lower()
        
        # Use SAME keywords as parse.py for consistency
        sports_keywords = [
            'nba', 'nfl', 'ufc', 'soccer', 'fifa', 'football', 'basketball', 
            'tennis', 'winner', 'bowl', 'championship', 'mlb', 'nhl', 'mls', 'pga',
            'super bowl', 'world cup', 'champions league', 'olympics', 'nba finals',
            'world series', 'stanley cup', 'march madness', 'ncaa', 'boxing match',
            'ufc fight', 'tennis match', 'golf tournament', 'basketball game',
            'football game', 'soccer game', 'baseball game', 'hockey game', 'premier league'
        ]
        
        # STRICT: Must contain exact sports keyword with whitespace boundaries (prevents 'nfl' in 'inflation')
        for keyword in sports_keywords:
            # Use whitespace boundary check to prevent 'nfl' matching inside 'inflation'
            if ((' ' + keyword + ' ') in (' ' + question + ' ') or
                question.startswith(keyword + ' ') or
                question.endswith(' ' + keyword) or
                question == keyword):
                return True
        return False
    
    def _fetch_from_events(self) -> List[Dict[str, Any]]:
        """Fetch markets from the events endpoint as fallback"""
        try:
            # Try to get active events only
            params = {"active": "true", "closed": "false", "limit": 500}
            response = self.session.get(f"{self.BASE_URL}/events", params=params)
            
            if response.status_code == 200:
                events = response.json()
                return self._extract_markets_from_events(events)
            else:
                print(f"❌ Events API error: {response.status_code}")
                return []
        except Exception as e:
            print(f"❌ Events fetch error: {str(e)}")
            return []
    
    def _extract_markets_from_events(self, events: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Extract and flatten markets from events"""
        markets = []
        
        for event in events:
            event_category = event.get('category')
            event_markets = event.get('markets', [])
            
            for market in event_markets:
                enriched_market = market.copy()
                
                # Add event category if market doesn't have one
                if not enriched_market.get('category') and event_category:
                    enriched_market['category'] = event_category
                
                markets.append(enriched_market)
        
        return markets
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session.close()
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.session.close()