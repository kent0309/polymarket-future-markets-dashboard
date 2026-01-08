"""
CLOB API client for real-time prices, orderbooks & trading data
https://clob.polymarket.com
"""
import requests
from typing import Dict, List, Optional, Any
import asyncio
import aiohttp
import json

class CLOBClient:
    """Client for Polymarket CLOB API - real-time prices, orderbooks & trading"""
    
    def __init__(self, base_url: str = "https://clob.polymarket.com"):
        self.base_url = base_url.rstrip('/')
        self.session = None
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    def __enter__(self):
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        pass
    
    async def get_markets_prices(self, market_ids: List[str] = None) -> List[Dict]:
        """Get real-time prices for markets"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            url = f"{self.base_url}/prices"
            params = {}
            if market_ids:
                params['market'] = ','.join(market_ids[:10])  # Limit to avoid URL too long
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', []) if isinstance(data, dict) else data
                else:
                    print(f"CLOB prices error: {response.status}")
                    return []
        except Exception as e:
            print(f"CLOB prices failed: {str(e)[:50]}...")
            return []
    
    async def get_orderbook(self, token_id: str) -> Dict:
        """Get orderbook for a specific token"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            url = f"{self.base_url}/book"
            params = {'token_id': token_id}
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    return {}
        except Exception as e:
            print(f"CLOB orderbook failed: {str(e)[:50]}...")
            return {}
    
    async def get_market_trades(self, market_id: str, limit: int = 100) -> List[Dict]:
        """Get recent trades for a market"""
        try:
            if not self.session:
                self.session = aiohttp.ClientSession()
                
            url = f"{self.base_url}/trades"
            params = {
                'market': market_id,
                'limit': min(limit, 100)  # API limit
            }
            
            async with self.session.get(url, params=params) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get('data', []) if isinstance(data, dict) else data
                else:
                    return []
        except Exception as e:
            print(f"CLOB trades failed: {str(e)[:50]}...")
            return []
    
    def get_markets_prices_sync(self, market_ids: List[str] = None) -> List[Dict]:
        """Synchronous version of get_markets_prices"""
        try:
            url = f"{self.base_url}/prices"
            params = {}
            if market_ids:
                params['market'] = ','.join(market_ids[:10])
                
            response = requests.get(url, params=params, timeout=10)
            if response.status_code == 200:
                data = response.json()
                return data.get('data', []) if isinstance(data, dict) else data
            return []
        except Exception as e:
            print(f"CLOB sync prices failed: {str(e)[:50]}...")
            return []
    
    def enhance_markets_with_clob_data(self, markets: List[Any]) -> List[Any]:
        """Enhance market data with real-time CLOB prices"""
        if not markets:
            return markets
            
        # Extract market IDs and token IDs
        market_ids = []
        token_map = {}  # token_id -> market_index
        
        for i, market in enumerate(markets):
            if hasattr(market, 'condition_id') and market.condition_id:
                market_ids.append(market.condition_id)
            
            # Map token IDs to market indices for price updates
            if hasattr(market, 'yes_token_id') and market.yes_token_id:
                token_map[market.yes_token_id] = i
            if hasattr(market, 'no_token_id') and market.no_token_id:
                token_map[market.no_token_id] = i
        
        # Get real-time prices from CLOB
        try:
            clob_prices = self.get_markets_prices_sync(market_ids)
            
            # Update market prices with CLOB data
            for price_data in clob_prices:
                if isinstance(price_data, dict):
                    token_id = price_data.get('token_id')
                    if token_id in token_map:
                        market_idx = token_map[token_id]
                        market = markets[market_idx]
                        
                        # Update with real-time CLOB price
                        price = float(price_data.get('price', 0))
                        if hasattr(market, 'yes_token_id') and market.yes_token_id == token_id:
                            market.yes_price = price
                        elif hasattr(market, 'no_token_id') and market.no_token_id == token_id:
                            market.no_price = price
                            
                        # Add CLOB metadata
                        if hasattr(market, 'clob_data'):
                            if not market.clob_data:
                                market.clob_data = {}
                            market.clob_data[token_id] = {
                                'price': price,
                                'timestamp': price_data.get('timestamp'),
                                'volume': price_data.get('volume', 0)
                            }
                            
            print(f"✅ Enhanced {len(markets)} markets with CLOB price data")
            
        except Exception as e:
            print(f"⚠️ CLOB enhancement failed: {str(e)[:50]}...")
        
        return markets