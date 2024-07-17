import pandas as pd
import pandas_market_calendars as mcal
from datetime import datetime, timedelta
from polygon import RESTClient
from typing import cast
from urllib3 import HTTPResponse
import json
import config
import numpy as np

def get_x_trading_days_ago(date_str, days):
    nyse = mcal.get_calendar('NYSE')

    end_date = datetime.now()
    start_date = end_date - timedelta(days=365)
    schedule = nyse.schedule(start_date=start_date, end_date=end_date)

    date_obj = pd.Timestamp(date_str)
    trading_days_up_to_date = schedule[schedule.index <= date_obj]

    ten_trading_days_ago = trading_days_up_to_date.index[-days]

    return ten_trading_days_ago.strftime('%Y-%m-%d')

def remove_elements_by_indexes(target_array, indexes_to_remove):
    mask = np.ones(len(target_array), dtype=bool)
    mask[indexes_to_remove] = False
    return target_array[mask]
def prepare_data(data):
    data = [{"Date": agg.timestamp, "Close": agg.close} for agg in data]

    df = pd.DataFrame(data)
    df['Date'] = pd.to_datetime(df['Date'], unit='ms')
    df.set_index('Date', inplace=True)
    df.index = df.index.tz_localize('UTC')
    df.index = df.index.tz_convert('America/New_York')
    df.index = df.index.tz_localize(None)

    start_hour, start_minute = 9, 30  # Start at 9:30 AM
    end_hour, end_minute = 16, 0  # End at 4:00 PM

    all_trading_days = np.unique(df.index.date)
    all_minutes = []

    for day in all_trading_days:
        start_datetime = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=start_hour, minute=start_minute)
        end_datetime = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=end_hour, minute=end_minute)
        trading_day_minutes = pd.date_range(start_datetime, end_datetime, freq='min')  # 'T' for minutely frequency
        all_minutes.extend(trading_day_minutes)

    complete_trading_minutes = pd.Series(all_minutes)

    x = np.arange(len(complete_trading_minutes))
    y = df["Close"].reindex(complete_trading_minutes).values
    log_y = np.log(y)

    missing_indexes = np.where(np.isnan(log_y))

    log_y_filtered = remove_elements_by_indexes(log_y, missing_indexes)
    x_filtered = remove_elements_by_indexes(x, missing_indexes)

    return x_filtered.tolist(), log_y_filtered.tolist()

with open("tickers.json", "r") as json_file:
    tickers = json.load(json_file)

client = RESTClient(config.API_KEY)

data = {}

for ticker in tickers:
    aggs = cast(HTTPResponse,
                client.get_aggs("MSFT", 1, 'minute',
                get_x_trading_days_ago(datetime.now().date() - timedelta(days=1),10),
                datetime.now().date() - timedelta(days=1), limit=10000),)

    x_and_y = prepare_data(aggs)

    data[ticker] = [x_and_y[0], x_and_y[1]]

with open("data.json", 'w') as json_file:
    json.dump(data, json_file)