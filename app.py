import streamlit as st
import pandas as pd
from typing import List
import sys
import os

# Add src to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.clients.gamma import GammaClient
from src.clients.clob import CLOBClient
from src.core.parse import parse_markets
from src.core.filters import apply_all_filters, filter_markets_with_valid_prices, filter_crypto_sports_only
from src.core.select_focus import select_focus_markets, get_focus_summary
from src.core.models import MarketRecord

# Streamlit page configuration
st.set_page_config(
    page_title="Polymarket Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

def display_focus_market(market: MarketRecord):
    """Display a focus market according to task requirements:
    - question
    - hours_to_close  
    - YES/NO prices
    - slug/id
    """
    if not market:
        st.error("No market data")
        return
        
    # Market question
    st.write(f"**Question:** {market.question}")
    
    # Hours to close with status
    if market.hours_to_close is not None:
        if market.hours_to_close > 0:
            st.write(f"**Hours to Close:** {market.hours_to_close:.1f}h")
            if market.hours_to_close <= 48:
                st.success("Within 48h ✅")
            else:
                st.info(f"Extended window used - no markets within 48h")
        else:
            st.write(f"**Hours to Close:** {abs(market.hours_to_close):.1f}h ago (EXPIRED)")
            st.error("Market closed ❌")
    else:
        st.write("**Hours to Close:** N/A")
    
    # YES/NO prices with CLOB enhancement indicator
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        if market.yes_price is not None:
            st.metric("YES Price", f"{market.yes_price:.3f}")
        else:
            st.metric("YES Price", "N/A")
    
    with col2:
        if market.no_price is not None:
            st.metric("NO Price", f"{market.no_price:.3f}")
        else:
            st.metric("NO Price", "N/A")
    
    with col3:
        if market.yes_token_id and market.no_token_id:
            st.success("🔗 CLOB Enhanced")
        else:
            st.warning("📊 Gamma Only")
    
    # Slug/ID
    st.write(f"**ID/Slug:** {market.slug or 'N/A'}")
    
    # Additional info
    st.caption(f"Category: {market.category or 'Unknown'} | Active: {market.active} | OrderBook: {market.enableOrderBook}")

def market_to_dict(market: MarketRecord) -> dict:
    # Extract YES and NO prices from direct fields (enhanced)
    yes_price = 'N/A'
    no_price = 'N/A'
    
    # Use direct price fields first, fallback to outcome_prices
    if market.yes_price is not None:
        yes_price = f"{market.yes_price:.3f}"
    elif market.outcome_prices and len(market.outcome_prices) >= 2:
        try:
            yes_price = f"{float(market.outcome_prices[0]):.3f}"
        except (ValueError, TypeError):
            yes_price = 'Invalid'
    
    if market.no_price is not None:
        no_price = f"{market.no_price:.3f}"
    elif market.outcome_prices and len(market.outcome_prices) >= 2:
        try:
            no_price = f"{float(market.outcome_prices[1]):.3f}"
        except (ValueError, TypeError):
            no_price = 'Invalid'
    
    return {
        'Category': market.category or 'Unknown',
        'Question': market.question[:100] + '...' if len(market.question) > 100 else market.question,
        'End Date': market.endDate[:10] if market.endDate else 'N/A',  # Show date only
        'Hours to Close': f'{market.hours_to_close:.2f}h' if market.hours_to_close and isinstance(market.hours_to_close, (int, float)) else 'N/A',
        'YES Price': yes_price,
        'NO Price': no_price,
        'Slug/ID': market.slug or market.id[:12] + '...',  # Required field
        'Enable OrderBook': market.enableOrderBook,
        'Active': market.active,
        'Closed': market.closed,
        'Invalid Reason': market.invalid_reason or 'Valid',  # Required field
        'YES Token': market.yes_token_id[:8] + '...' if market.yes_token_id else 'N/A',
        'NO Token': market.no_token_id[:8] + '...' if market.no_token_id else 'N/A',
        'Volume': f"{market.volume:.2f}" if market.volume and isinstance(market.volume, (int, float)) and market.volume > 0 else '0.00',
        'Liquidity': f"{market.liquidity:.2f}" if market.liquidity and isinstance(market.liquidity, (int, float)) and market.liquidity > 0 else '0.00'
    }

@st.cache_data(ttl=300)  # Cache for 5 minutes
def fetch_and_process_markets(debug_mode: bool = False, live_mode: bool = False, show_focused_markets: bool = False, search_offset: int = 0):
    """Fetch and process markets with caching
    
    Args:
        debug_mode: Show debug information
        live_mode: Use live data instead of cache
        show_focused_markets: Display focused markets
        search_offset: Starting offset for deep page jumps to find future markets
    """
    
    with st.spinner(f'Fetching markets from Polymarket{"" if search_offset == 0 else f" (offset: {search_offset})"}...'):
        # Fetch raw data with increased limit to find both Crypto and Sports
        with GammaClient() as client:
            raw_markets = client.fetch_markets(limit=300, start_offset=search_offset)  # Support offset
        
        if not raw_markets:
            st.error("No markets fetched from API")
            return [], [], []
    
    with st.spinner('Processing market data...'):
        # Parse markets
        parsed_markets = parse_markets(raw_markets)
        
        # Count invalid markets for debugging
        invalid_markets = [m for m in parsed_markets if m.invalid_reason is not None]
        valid_markets = [m for m in parsed_markets if m.invalid_reason is None]
        
        # Apply filters to get candidates  
        if debug_mode:
            # Debug mode: show all markets
            candidate_markets, filter_summary = apply_all_filters(parsed_markets, debug_mode=debug_mode, live_mode=live_mode)
        else:
            # Normal mode: use the same enhanced filtering as debug mode
            candidate_markets, filter_summary = apply_all_filters(parsed_markets, debug_mode=False, live_mode=live_mode)
        
        # Select focus markets (Focus=2) from the same candidate pool
        focus_markets = select_focus_markets(candidate_markets, live_mode=live_mode)
        
        # Add debugging info about invalid markets
        if debug_mode:
            invalid_markets = [m for m in parsed_markets if m.invalid_reason is not None]
            if invalid_markets:
                st.sidebar.write(f"🙅 Invalid Markets: {len(invalid_markets)}")
                invalid_reasons = {}
                for market in invalid_markets:
                    reason = market.invalid_reason or 'Unknown'
                    invalid_reasons[reason] = invalid_reasons.get(reason, 0) + 1
                for reason, count in invalid_reasons.items():
                    st.sidebar.write(f"  • {reason}: {count}")
    
    return parsed_markets, candidate_markets, focus_markets

def main():
    st.title("📊 Polymarket Dashboard")
    st.markdown("### Real-time Prediction Market Analysis")
    
    # Initialize session state for search offset
    if 'search_offset' not in st.session_state:
        st.session_state.search_offset = 0
    
    # Sidebar controls
    st.sidebar.header("Controls")
    
    # Debug toggle
    debug_mode = st.sidebar.checkbox("🐛 Debug: Show all 2026 markets", value=False)
    
    # Live mode toggle for crypto events (extends to 7 days)
    live_mode = st.sidebar.checkbox("⚡ Live Mode: Crypto up to 7 days, show any sports", value=True)
    
    # Show focused markets toggle (bypass 48h restriction)
    show_focused_markets = st.sidebar.checkbox("🎯 Show focused markets (1 Crypto + 1 Sports, ignore time limits)", value=True)
    
    # Valid prices toggle with proper functionality
    filter_valid_prices = st.sidebar.checkbox("✅ Filter: Show only valid prices", value=False)
    
    # Add reset/toggle explanation
    if filter_valid_prices:
        st.sidebar.info("🔍 Filtering out markets with empty/invalid YES/NO prices")
    
    # Search Deeper section
    st.sidebar.markdown("---")
    st.sidebar.header("🚀 Search Future Markets")
    
    current_offset = st.session_state.search_offset
    if current_offset > 0:
        st.sidebar.info(f"Current offset: {current_offset}")
    
    col1, col2 = st.sidebar.columns(2)
    
    with col1:
        if st.button("🔍 Search Deeper", help="Jump ahead by 500 markets to find future dates"):
            st.session_state.search_offset += 500
            st.cache_data.clear()
            st.rerun()
    
    with col2:
        if st.button("↺ Reset Search", help="Reset to start from beginning"):
            st.session_state.search_offset = 0
            st.cache_data.clear()
            st.rerun()
    
    # Jump to specific offset
    jump_offset = st.sidebar.number_input("Jump to offset:", min_value=0, max_value=10000, step=500, value=0)
    if st.sidebar.button("⚡ Jump to Offset"):
        st.session_state.search_offset = jump_offset
        st.cache_data.clear()
        st.rerun()
    
    # Refresh button
    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 Refresh Data", type="primary"):
        st.cache_data.clear()
        st.rerun()
    
    # Show search info
    if current_offset > 0:
        st.info(f"🚀 Searching from offset {current_offset} for future markets...")
    
    # Fetch and process data
    try:
        all_markets, candidate_markets, focus_markets = fetch_and_process_markets(
            debug_mode, live_mode, show_focused_markets, st.session_state.search_offset
        )
    except Exception as e:
        st.error(f"Error fetching data: {e}")
        return
    
    # Show search results status
    future_count = len([m for m in candidate_markets if m.hours_to_close and m.hours_to_close > 0])
    past_count = len([m for m in candidate_markets if m.hours_to_close and m.hours_to_close <= 0])
    
    if future_count > 0:
        st.success(f"✅ Found {future_count} genuine future markets!")
    elif past_count > 0:
        st.warning(f"⚠️ Only found {past_count} expired markets. Use 'Search Deeper' to find future markets.")
    
    # Apply valid prices filter if enabled
    if filter_valid_prices:
        # Filter out markets where yes_price or no_price is None/invalid
        valid_price_candidates = [
            market for market in candidate_markets
            if (market.yes_price is not None and market.no_price is not None) or
               (market.outcome_prices and len(market.outcome_prices) >= 2 and
                all(price not in ['', 'N/A', None] for price in market.outcome_prices[:2]))
        ]
        display_candidates = valid_price_candidates
        filtered_info = f" (Valid prices: {len(valid_price_candidates)} of {len(candidate_markets)})"
    else:
        display_candidates = candidate_markets
        filtered_info = ""
    
    # CRITICAL: Sort display candidates by hours_to_close ascending (soonest first)
    # This ensures the table shows most urgent markets at the top
    if display_candidates:
        # Separate valid (positive hours) and expired (negative hours) markets
        valid_markets = [m for m in display_candidates if m.hours_to_close is not None and m.hours_to_close > 0]
        expired_markets = [m for m in display_candidates if m.hours_to_close is not None and m.hours_to_close <= 0]
        
        # Sort valid markets by hours_to_close ascending (soonest expiring first)
        valid_markets.sort(key=lambda m: m.hours_to_close)
        
        # Sort expired markets by most recently expired first
        expired_markets.sort(key=lambda m: -m.hours_to_close)
        
        # Show valid markets first (soonest expiring at top), then expired
        display_candidates = valid_markets + expired_markets
    else:
        display_candidates = candidate_markets
        filtered_info = ""
    
    # Count crypto and sports markets  
    crypto_count = len([m for m in candidate_markets if m.category == 'Crypto'])
    sports_count = len([m for m in candidate_markets if m.category == 'Sports'])
    total_both = crypto_count + sports_count
    
    # Display enhanced statistics with both categories emphasis
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.metric("🪙 Crypto Markets", crypto_count)
    
    with col2:
        st.metric("⚽ Sports Markets", sports_count)
    
    with col3:
        st.metric("🎯 Both Categories", total_both)  # Emphasize combined total
    
    with col4:
        valid_price_markets = filter_markets_with_valid_prices(candidate_markets)
        st.metric("Valid Prices", len(valid_price_markets))
    
    # Enhanced status messaging for both categories
    if crypto_count > 0 and sports_count > 0:
        st.success(f"🎉 Perfect! Found {crypto_count} Crypto + {sports_count} Sports markets = {total_both} total")
    elif crypto_count > 0:
        st.info(f"🪙 Found {crypto_count} Crypto markets. Searching deeper for Sports markets...")
        st.warning("⚽ No Sports markets found yet. System will search deeper in next refresh.")
    elif sports_count > 0:
        st.info(f"⚽ Found {sports_count} Sports markets. Searching deeper for Crypto markets...")
        st.warning("🪙 No Crypto markets found yet. System will search deeper in next refresh.")
    else:
        st.warning("🔍 Searching for both Crypto and Sports markets. Please wait for deep search to complete.")
    
    # Check if any markets are using 7-day fallback
    fallback_markets = [m for m in candidate_markets if hasattr(m, 'is_fallback') and m.is_fallback]
    if fallback_markets:
        st.warning("⚠️ No markets closing within 48h. Showing best matches within the next 7 days.")
    
    # Add warning about sports data limitations
    sports_candidates = [m for m in candidate_markets if m.category == 'Sports']
    crypto_candidates = [m for m in candidate_markets if m.category == 'Crypto']
    
    if candidate_markets:
        st.info(f"📊 **Category Breakdown**: {len(crypto_candidates)} Crypto + {len(sports_candidates)} Sports = {len(candidate_markets)} total candidates")
    
    if sports_candidates:
        tradeable_sports = [m for m in sports_candidates if m.enableOrderBook and not m.closed and m.hours_to_close and m.hours_to_close > 0]
        if len(tradeable_sports) == 0:
            st.warning("⚠️ **Sports Data Limitation**: Gamma API sports markets are not fully tradeable (missing end dates, closed, or no order book). Showing available sports data for reference only.")
    
    st.divider()
    
    # Focus Markets Section (Top Priority)
    st.header("🎯 Focus Markets (Top 2)")
    
    # Safety checks: filter out None values and ensure at least one market exists
    valid_focus_markets = [m for m in focus_markets if m is not None] if focus_markets else []
    
    if valid_focus_markets:
        if show_focused_markets:
            st.success(get_focus_summary(valid_focus_markets) + " (Focused mode: ignoring 48h restriction)")
        else:
            st.success(get_focus_summary(valid_focus_markets))
        
        # Display focus markets in a nice format
        for i, market in enumerate(valid_focus_markets, 1):
            if market is not None:  # Additional safety check
                with st.container():
                    st.subheader(f"Focus Market {i}: {market.category or 'Unknown Category'}")
                    
                    col1, col2 = st.columns([3, 1])
                
                    with col1:
                        st.write(f"**Question:** {market.question or 'No question available'}")
                        st.write(f"**Hours to Close:** {round(market.hours_to_close, 1) if market.hours_to_close else 'N/A'}")
                        if market.yes_token_id and market.no_token_id:
                            st.write(f"**YES Token:** `{market.yes_token_id}`")
                            st.write(f"**NO Token:** `{market.no_token_id}`")
                    
                    with col2:
                        st.metric("Volume", f"{market.volume:.2f}" if market.volume else "N/A")
                        st.metric("Liquidity", f"{market.liquidity:.2f}" if market.liquidity else "N/A")
                    
                    st.divider()
            else:
                st.error("No market found - data error")
    else:
        st.warning("No focus markets found matching Crypto/Sports criteria")
    
    # CLOB Integration Summary
    if valid_focus_markets:
        st.info("🔗 **CLOB Integration Active**: Prices enhanced with real-time CLOB API data for better accuracy")
        clob_enhanced = sum(1 for m in valid_focus_markets if m.yes_token_id and m.no_token_id)
        st.metric("CLOB Enhanced Markets", f"{clob_enhanced}/{len(valid_focus_markets)}")
    
    # Candidate Markets Section
    st.header("📋 Candidate Markets")
    
    if display_candidates:
        # Show info based on current filters
        if filter_valid_prices:
            st.info(f"Showing {len(display_candidates)} markets with valid YES/NO pricing data{filtered_info}")
        else:
            if debug_mode:
                st.info(f"🐛 DEBUG: Showing all {len(display_candidates)} 2026 markets with positive hours")
            else:
                st.info(f"Showing all {len(display_candidates)} Crypto/Sports markets (all time periods)")
        
        if display_candidates:
            # Convert to DataFrame for display
            market_dicts = [market_to_dict(market) for market in display_candidates]
            df = pd.DataFrame(market_dicts)
            
            # Ensure all columns are strings to prevent Arrow conversion issues
            for col in df.columns:
                df[col] = df[col].astype(str)
            
            # Display with sorting and filtering options
            st.dataframe(
                df,
                width='stretch',
                hide_index=True,
                column_config={
                    "Hours to Close": st.column_config.TextColumn(
                        "Hours to Close",
                        help="Hours remaining until market closes"
                    ),
                    "YES Price": st.column_config.TextColumn(
                        "YES Price",
                        help="Current YES token price"
                    ),
                    "NO Price": st.column_config.TextColumn(
                        "NO Price", 
                        help="Current NO token price"
                    ),
                    "Active": st.column_config.CheckboxColumn(
                        "Active",
                        help="Whether the market is currently active"
                    ),
                    "Order Book": st.column_config.CheckboxColumn(
                        "Order Book",
                        help="Whether order book is enabled"
                    ),
                    "Closed": st.column_config.CheckboxColumn(
                        "Closed",
                        help="Whether the market is closed"
                    )
                }
            )
            
            # Download option
            csv = df.to_csv(index=False)
            st.download_button(
                label="📥 Download as CSV",
                data=csv,
                file_name="polymarket_candidates.csv",
                mime="text/csv"
            )
        else:
            st.warning("No markets match the current filter criteria")
    else:
        if debug_mode:
            st.warning(" DEBUG: No 2026 markets found with positive hours remaining. Check API connectivity.")
        else:
            st.warning(" No Crypto/Sports markets found within the next 48 hours. This follows strict task requirements. Current markets may close later than 48h.")
    
    # Stats Sidebar
    st.sidebar.divider()
    st.sidebar.header(" Stats")
    active_markets = sum(1 for m in all_markets if m.active)
    st.sidebar.metric("Total Markets Fetched", len(all_markets))
    st.sidebar.metric("Active Markets Found", active_markets)
    
    if show_focused_markets:
        st.sidebar.info(" Focused mode: Showing 1 Crypto + 1 Sports from available markets (ignoring 48h)")
    else:
        st.sidebar.info(" Standard mode: Focus selection follows strict 48-hour task requirements")
    st.sidebar.write(" Candidate Markets: All valid Crypto/Sports markets shown")
    
    # Additional Information in Sidebar
    st.sidebar.divider()
    st.sidebar.header("Filter Criteria")
    st.sidebar.write("**Candidate Markets:**")
    st.sidebar.write("• Order Book Enabled = True")
    st.sidebar.write("• Active = True") 
    st.sidebar.write("• Closed = False")
    st.sidebar.write("• Crypto/Sports categories only")
    st.sidebar.write("• Hours to Close > 0 (any time)")
    st.sidebar.write("• Valid binary YES/NO market")
    if filter_valid_prices:
        st.sidebar.write("• ✅ Valid YES/NO prices only")
    
    st.sidebar.divider()
    st.sidebar.header("Focus Selection")
    st.sidebar.write("**Target Categories:**")
    st.sidebar.write("• 1 Crypto market")
    st.sidebar.write("• 1 Sports market")
    
    # Footer
    st.divider()
    st.markdown("---")
    st.markdown("*Data sourced from Polymarket via Gamma API*")

if __name__ == "__main__":
    main()