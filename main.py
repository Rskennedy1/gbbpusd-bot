import os
import time
import requests
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime
import pytz

TELEGRAM_TOKEN = os.getenv9156050655:AAEUvDrlmJTbfvuzcGb2WdbijvxYquXgbO0
TELEGRAM_CHAT_ID = os.getenv9156050655
PAIR = "GBPUSD=X"
LOT = 0.01

def send_telegram(message):
    url = f"https://api.telegram.org/bot9156050655:AAEUvDrlmJTbfvuzcGb2WdbijvxYquXgbO0/sendMessage"
    data = {"chat_id": 9156050655, "text": message, "parse_mode": "Markdown"}
    try:
        requests.post(url, data=data, timeout=10)
    except Exception as e:
        print("Erreur Telegram:", e)

def get_data():
    df_h1 = yf.download(PAIR, period="5d", interval="1h", progress=False)
    df_m15 = yf.download(PAIR, period="2d", interval="15m", progress=False)
    return df_h1, df_m15

def rsi_calc(series, length=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0)
    loss = -delta.where(delta < 0, 0)
    avg_gain = gain.ewm(com=length-1, min_periods=length).mean()
    avg_loss = loss.ewm(com=length-1, min_periods=length).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def ema_calc(series, length):
    return series.ewm(span=length, adjust=False).mean()

def macd_calc(series):
    ema12 = ema_calc(series, 12)
    ema26 = ema_calc(series, 26)
    macd = ema12 - ema26
    signal = macd.ewm(span=9, adjust=False).mean()
    return macd, signal

def atr_calc(df, length=14):
    high = df['High']
    low = df['Low']
    close = df['Close']
    tr1 = high - low
    tr2 = abs(high - close.shift())
    tr3 = abs(low - close.shift())
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    return tr.ewm(alpha=1/length, adjust=False).mean()

def calculate_vote(df):
    vote = 0
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df['RSI'] = rsi_calc(df['Close'], 14)
    df['EMA20'] = ema_calc(df['Close'], 20)
    df['EMA50'] = ema_calc(df['Close'], 50)
    df['EMA200'] = ema_calc(df['Close'], 200)
    df['MACD'], df['MACD_SIGNAL'] = macd_calc(df['Close'])
    df['ATR'] = atr_calc(df, 14)
    df['BB_MID'] = df['Close'].rolling(20).mean()
    df['BB_STD'] = df['Close'].rolling(20).std()
    df['BB_UP'] = df['BB_MID'] + 2 * df['BB_STD']
    df['BB_LOW'] = df['BB_MID'] - 2 * df['BB_STD']
    low14 = df['Low'].rolling(14).min()
    high14 = df['High'].rolling(14).max()
    df['STOCH_K'] = 100 * (df['Close'] - low14) / (high14 - low14)
    last = df.iloc[-1]
    price = float(last['Close'])
    if last['RSI'] < 30: vote += 15
    elif last['RSI'] > 70: vote -= 15
    if price > last['EMA20'] > last['EMA50']: vote += 15
    elif price < last['EMA20'] < last['EMA50']: vote -= 15
    if price > last['EMA200']: vote += 10
    else: vote -= 10
    if last['MACD'] > last['MACD_SIGNAL']: vote += 15
    else: vote -= 15
    if price <= last['BB_LOW']: vote += 10
    elif price >= last['BB_UP']: vote -= 10
    if last['STOCH_K'] < 20: vote += 10
    elif last['STOCH_K'] > 80: vote -= 10
    body = abs(last['Close'] - last['Open'])
    upper_wick = last['High'] - max(last['Close'], last['Open'])
    lower_wick = min(last['Close'], last['Open']) - last['Low']
    if lower_wick > body * 2: vote += 12
    if upper_wick > body * 2: vote -= 12
    support = float(df['Low'].tail(20).min())
    resistance = float(df['High'].tail(20).max())
    atr = float(last['ATR'])
    return vote, price, support, resistance, atr

def check_session():
    tz = pytz.timezone("Indian/Antananarivo")
    now = datetime.now(tz)
    return 8 <= now.hour < 20, now

def main_loop():
    send_telegram("Robot GBPUSD connecte - Surveillance en cours - Lot 0.01")
    last_alert_price = 0
    while True:
        in_session, now = check_session()
        if not in_session:
            time.sleep(600)
            continue
        try:
            df_h1, df_m15 = get_data()
            vote_h1, price, sup, res, atr = calculate_vote(df_h1)
            vote_m15, _, _, _, _ = calculate_vote(df_m15)
            vote_total = vote_h1 + vote_m15
            print(f"{now} Prix {price:.4f} Vote {vote_total}")
            if abs(price - last_alert_price) < 0.0010:
                time.sleep(900)
                continue
            if vote_total <= -70:
                entry = res
                sl = res + atr * 1.5
                tp = sup - atr * 0.5
                msg = f"ALERTE SELL FORT GBPUSD\nVote: {vote_total}\nPrix: {price:.4f}\nEntree SELL LIMIT {entry:.4f}\nSL: {sl:.4f}\nTP: {tp:.4f}\nLot: {LOT}"
                send_telegram(msg)
                last_alert_price = price
            elif vote_total >= 70:
                entry = sup
                sl = sup - atr * 1.5
                tp = res + atr * 0.5
                msg = f"ALERTE BUY FORT GBPUSD\nVote: {vote_total}\nPrix: {price:.4f}\nEntree BUY LIMIT {entry:.4f}\nSL: {sl:.4f}\nTP: {tp:.4f}\nLot: {LOT}"
                send_telegram(msg)
                last_alert_price = price
        except Exception as e:
            print("Erreur:", e)
        time.sleep(900)

if _name_ == "_main_":
    main_loop()
