import yfinance as yf
import pandas as pd
import datetime
import os

def get_nifty500_tickers():
    url = "https://archives.nseindia.com/content/indices/ind_nifty500list.csv"
    try:
        df = pd.read_csv(url)
        return df['Symbol'].tolist()
    except Exception as e:
        print(f"Could not fetch Nifty 500 list: {e}")
        return ['RELIANCE', 'TCS', 'HDFCBANK', 'TRENT']

def screen_market():
    end_date = datetime.datetime.now()
    start_date = end_date - datetime.timedelta(days=400)
    
    # Increase limit to 500 for a full scan
    all_tickers = get_nifty500_tickers()
    limit = len(all_tickers)
    tickers_to_scan = all_tickers[:limit]
    
    print(f"Fetching Benchmark (^NSEI)...")
    bench_data = yf.download('^NSEI', start=start_date, end=end_date, progress=False)
    if isinstance(bench_data.columns, pd.MultiIndex):
        bench_data.columns = bench_data.columns.get_level_values(0)

    final_watchlist = []
    print(f"Scanning {limit} stocks. This may take a moment...")

    for symbol in tickers_to_scan:
        ticker = f"{symbol}.NS"
        try:
            df = yf.download(ticker, start=start_date, end=end_date, progress=False)
            if df.empty or len(df) < 200: continue
            
            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            # Calculations
            current_price = df['Close'].iloc[-1]
            sma200 = df['Close'].rolling(window=200).mean().iloc[-1]
            high_52w = df['High'].tail(252).max()
            
            # Volume Logic (1.5x average volume)
            current_vol = df['Volume'].iloc[-1]
            avg_vol_20 = df['Volume'].rolling(window=20).mean().iloc[-1]
            volume_multiplier = round(current_vol / avg_vol_20, 2)

            # Relative Strength (3-Month)
            stock_ret = (df['Close'].iloc[-1] - df['Close'].iloc[-63]) / df['Close'].iloc[-63]
            bench_aligned = bench_data.reindex(df.index).ffill()
            bench_ret = (bench_aligned['Close'].iloc[-1] - bench_aligned['Close'].iloc[-63]) / bench_aligned['Close'].iloc[-63]
            
            dist_from_high = round(((current_price - high_52w) / high_52w) * 100, 2)
            
            # --- CRITERIA CHECK ---
            if (current_price > sma200 and 
                dist_from_high > -15 and 
                stock_ret > bench_ret and 
                volume_multiplier > 1.2): # 20% above avg volume
                
                final_watchlist.append({
                    'Date': end_date.strftime('%Y-%m-%d'),
                    'Symbol': symbol,
                    'Price': round(current_price, 2),
                    'Vol_Multiplier': volume_multiplier,
                    'Dist_from_High_%': dist_from_high,
                    'Above_200SMA': True,
                    'Beating_Nifty': True
                })
        except:
            continue

    return pd.DataFrame(final_watchlist)

if __name__ == "__main__":
    results_df = screen_market()
    
    if not results_df.empty:
        # Create a filename with today's date
        today = datetime.datetime.now().strftime('%Y-%m-%d')
        filename = f"SOIC_Watchlist_{today}.xlsx"
        
        # Save to Excel
        results_df.to_excel(filename, index=False)
        
        print("\n" + "="*50)
        print(f"SUCCESS: Watchlist saved to {filename}")
        print("="*50)
        print(results_df[['Symbol', 'Price', 'Vol_Multiplier', 'Dist_from_High_%']].to_string(index=False))
    else:
        print("\nNo stocks met the criteria today.")