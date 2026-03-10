import yfinance as yf
import pandas as pd
import numpy as np
from ta.momentum import RSIIndicator
from ta.trend import MACD, SMAIndicator
from ta.volatility import BollingerBands, AverageTrueRange
from sklearn.ensemble import RandomForestClassifier
from scipy.stats import norm
import warnings

warnings.filterwarnings('ignore')

def get_stock_prediction(ticker: str):
    # Fetch Data
    stock = yf.Ticker(ticker)
    
    # Try fetching company info gracefully
    try:
        info = stock.info
        company_name = info.get('longName', ticker.upper())
        sector = info.get('sector', 'Unknown Sector')
    except Exception:
        company_name = ticker.upper()
        sector = "Unknown Sector"

    df = stock.history(period="5y")
    if df.empty:
        raise ValueError(f"Ticker '{ticker}' is invalid or has no available data. Please check the spelling and try again.")

    # Standardize column names (sometimes they might be lowercase or multi-index depending on yfinance version)
    df.columns = [str(c[0]) if isinstance(c, tuple) else str(c) for c in df.columns]
    
    # Calculate indicators
    df['RSI'] = RSIIndicator(df['Close'], window=14).rsi()
    macd = MACD(df['Close'])
    df['MACD'] = macd.macd()
    df['MACD_Diff'] = macd.macd_diff()
    
    bb = BollingerBands(df['Close'])
    df['BB_Width'] = bb.bollinger_wband()
    
    df['ATR'] = AverageTrueRange(df['High'], df['Low'], df['Close']).average_true_range()
    df['SMA_20'] = SMAIndicator(df['Close'], window=20).sma_indicator()
    df['SMA_50'] = SMAIndicator(df['Close'], window=50).sma_indicator()
    
    # Feature engineering
    df['Close_to_SMA20'] = df['Close'] / df['SMA_20'] - 1
    df['Close_to_SMA50'] = df['Close'] / df['SMA_50'] - 1
    df['Daily_Return'] = df['Close'].pct_change()

    # Target: 1 if next day close > today close, else 0
    df['Target'] = (df['Close'].shift(-1) > df['Close']).astype(int)

    # Need a copy of the dataframe with indicators for charting later
    chart_df = df.copy()

    # Drop NaNs for training
    df = df.dropna()

    if len(df) < 100:
        raise ValueError("Not enough data to train the model after dropping NaNs.")

    # Features
    features = ['RSI', 'MACD', 'MACD_Diff', 'BB_Width', 'ATR', 'Close_to_SMA20', 'Close_to_SMA50', 'Daily_Return']
    
    X = df[features]
    y = df['Target']

    # For prediction, we need the latest available features
    X_train = X.iloc[:-1]
    y_train = y.iloc[:-1]
    
    X_latest = X.iloc[[-1]]

    # Train Model
    clf = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=5)
    clf.fit(X_train, y_train)

    # Prediction
    pred = clf.predict(X_latest)[0]
    probs = clf.predict_proba(X_latest)[0]
    confidence = probs[1] if pred == 1 else probs[0]
    
    # Tweak threshold for neutral
    verdict = "Bullish" if pred == 1 and confidence > 0.52 else "Bearish" if pred == 0 and confidence > 0.52 else "Neutral"

    # Feature Importance
    importances = clf.feature_importances_
    importance_df = pd.DataFrame({'Feature': features, 'Importance': importances})
    importance_df = importance_df.sort_values(by='Importance', ascending=False)
    
    feature_names_mapping = {
        'RSI': 'Relative Strength Index (RSI)',
        'MACD': 'MACD (Trend)',
        'MACD_Diff': 'MACD Histogram Momentum',
        'BB_Width': 'Bollinger Bands Volatility',
        'ATR': 'Average True Range (ATR)',
        'Close_to_SMA20': 'Price vs 20-Day SMA',
        'Close_to_SMA50': 'Price vs 50-Day SMA',
        'Daily_Return': 'Recent Price Action'
    }
    
    all_features_mapped = [{'feature': feature_names_mapping.get(row['Feature'], row['Feature']), 'importance': row['Importance']} for _, row in importance_df.iterrows()]
    top_3_labels = [f['feature'] for f in all_features_mapped[:3]]

    # T+5 Range Calculation
    recent_returns = df['Daily_Return'].tail(252) # Last year of trading days
    daily_vol = recent_returns.std()
    
    t5_vol = daily_vol * np.sqrt(5)
    
    current_price = df['Close'].iloc[-1].item() if hasattr(df['Close'].iloc[-1], 'item') else float(df['Close'].iloc[-1])
    range_high = current_price * (1 + t5_vol * 1.96)
    range_low = current_price * (1 - t5_vol * 1.96)

    # Probabilities
    mean_return = recent_returns.mean() * 5 
    
    def range_prob(lower_pct, upper_pct):
        z_lower = (lower_pct - mean_return) / t5_vol
        z_upper = (upper_pct - mean_return) / t5_vol
        return norm.cdf(z_upper) - norm.cdf(z_lower)

    prob_up_big = 1.0 - norm.cdf((0.05 - mean_return) / t5_vol)
    prob_up_small = range_prob(0, 0.05)
    prob_down_small = range_prob(-0.05, 0)
    prob_down_big = norm.cdf((-0.05 - mean_return) / t5_vol)

    return {
        "ticker": ticker.upper(),
        "company_name": company_name,
        "sector": sector,
        "current_price": round(current_price, 2),
        "verdict": verdict,
        "confidence": confidence,
        "t5_high": round(range_high, 2),
        "t5_low": round(range_low, 2),
        "top_features": top_3_labels,
        "all_feature_importances": all_features_mapped,
        "probs": {
             "> +5% Target": prob_up_big,
             "0% to +5% Target": prob_up_small,
             "-5% to 0% Target": prob_down_small,
             "< -5% Target": prob_down_big
        },
        "history_df": chart_df.tail(120)  # Return roughly 6 months of data for the chart
    }

if __name__ == "__main__":
    import json
    res = get_stock_prediction("AAPL")
    # Exclude dataframe from printout
    del res['history_df']
    print(json.dumps(res, indent=2))
