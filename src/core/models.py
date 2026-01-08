from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class MarketRecord(BaseModel):
    """Data model for a Polymarket market record - matches task specification exactly"""
    
    # Core market identifiers (task required fields)
    id: str  # Main identifier (condition_id)
    slug: Optional[str] = None
    question: Optional[str] = None
    category: Optional[str] = None
    
    # Timing (task required fields)
    endDate: Optional[str] = None  # ISO format
    hours_to_close: Optional[float] = None
    
    # Market status (task required fields)
    enableOrderBook: bool = False
    active: bool = False
    closed: bool = False
    
    # Token and pricing (task required fields)
    yes_token_id: Optional[str] = None
    no_token_id: Optional[str] = None
    yes_price: Optional[float] = None
    no_price: Optional[float] = None
    is_fallback: bool = False  # Indicates if this market uses 7-day fallback window
    
    # Validation (task required field)
    invalid_reason: Optional[str] = None
    
    # Internal/additional fields (for compatibility)
    condition_id: Optional[str] = None  # Backup of original ID
    end_date_iso: Optional[str] = None  # Backup of original date
    enable_order_book: Optional[bool] = None  # Backup of original field
    
    # Token and pricing data (internal)
    outcomes: List[str] = []  # Parsed from JSON string
    clob_token_ids: List[str] = []  # Parsed from JSON string  
    outcome_prices: List[str] = []  # Parsed from JSON string
    
    # Market data
    volume: Optional[float] = None
    liquidity: Optional[float] = None
    description: Optional[str] = None
    tags: Optional[List[str]] = None
    
    # CLOB enhanced data
    clob_data: Optional[dict] = None
    
    class Config:
        # Allow extra fields that might come from the API
        extra = "allow"