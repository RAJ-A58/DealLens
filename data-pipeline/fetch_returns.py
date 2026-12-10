from pathlib import Path
import pandas as pd
import yfinance as yf

def load_raw_deals(csv_path: Path) -> pd.DataFrame:  #return type  and parameter type hints added
    """Load raw deals data from a CSV file."""
    df = pd.read_csv(csv_path)
    df["announcement_date"] = pd.to_datetime(df["announcement_date"])
    return df


def get_3yr_return(ticker: str , start_date: pd.Timestamp)-> float:
    end_date= start_date + pd.DateOffset(years=3)
    fetch_end=end_date + pd.Timedelta(days=7)
    data=yf.download(
        ticker, 
        start=start_date, 
        end=fetch_end , 
        auto_adjust=True, 
        progress=False
    )
    if data.empty or "Close" not in data:
        raise ValueError (f"No price data found for {ticker}")
    
    prices = data["Close"].squeeze().dropna()
    prices = prices[prices.index <= end_date]
    
    if len(prices) < 2:
        raise ValueError(f"Not enough trading days for {ticker} between {start_date.date()} and {end_date.date()}")
    
    start_price = float(prices.iloc[0])
    end_price = float(prices.iloc[-1])  # -1 means last element in pyton
    return (end_price / start_price) - 1.0
    
def compute_deal_alpha(row: pd.Series)-> float | None:
    try:
        acq_ret=get_3yr_return(row["acquirer_ticker"], row["announcement_date"])
        etf_ret=get_3yr_return(row["sector_etf"], row["announcement_date"])
        
        return round((acq_ret - etf_ret) * 100, 2)
    except Exception as e:
        print(f"[WARN] Failed for {row['deal_id']}: {e}")
        return None
    
def main() -> None:
    base_dir= Path(__file__).resolve().parent
    raw_path= base_dir / "raw_deals.csv"
    output_path= base_dir / "deal_alpha.csv"
    
    df= load_raw_deals(raw_path)
    df["alpha_3yr_pct"]= df.apply(compute_deal_alpha, axis=1)
    
    print("\n-- 3-Year Deal Alpha Summary --")
    print(df[["deal_id", "acquirer_ticker", "sector_etf", "goodwill_impaired", "alpha_3yr_pct"]])
    
    df.to_csv(output_path, index=False)
    print(f"\nSaved to {output_path}")
    
if __name__ == "__main__":
    main()