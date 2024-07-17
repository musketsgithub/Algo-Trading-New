import pandas as pd
import json
import numpy as np
import datetime
import os
from scipy.interpolate import splrep, splev

def remove_elements_by_indexes(target_array, indexes_to_remove):
    mask = np.ones(len(target_array), dtype=bool)
    mask[indexes_to_remove] = False
    return target_array[mask]
def unpack_data(ticker, start, end):
    with open(f"/Users/isaiahhoussou/Local Sites/Algo-Trading-New/data/{ticker}.json", "r") as file:
        data = json.load(file)

    df = pd.DataFrame(data)
    df.rename(columns={'c': 'Close', 'v': 'Volume', 't': 'Date'}, inplace=True)
    df['Date'] = pd.to_datetime(df['Date'], unit='ms')
    df.set_index('Date', inplace=True)
    df.index = df.index.tz_localize('UTC')
    df.index = df.index.tz_convert('America/New_York')
    df.index = df.index.tz_localize(None)

    # Solely for Plotting and Visualization Purposes
    start_date = datetime.date(start[0], start[1], start[2])
    end_date = datetime.date(end[0], end[1], end[2])
    zoomed_df = df[start_date:end_date]

    start_hour, start_minute = 9, 30  # Start at 9:30 AM
    end_hour, end_minute = 16, 0  # End at 4:00 PM

    all_trading_days = np.unique(zoomed_df.index.date)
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

    return x_filtered, log_y_filtered

def give_knots(x, interval_length, lower_bound):
    return np.arange(np.max(x), lower_bound, -interval_length)[1:][::-1]

def open_trade(ticker, entry_price):
    with open("open_trades.json", "r") as json_file:
        # Load JSON data from file
        data = json.load(json_file)

    data[ticker] = {"Entry Price": entry_price}

    with open("open_trades.json", "w") as json_file:
        # Write data to file
        json.dump(data, json_file, indent=4)

def close_trade(ticker):
    with open("/Users/isaiahhoussou/Local Sites/Algo-Trading-New/backtesting/open_trades.json", "r") as json_file:
        # Load JSON data from file
        data = json.load(json_file)

    entry_price = data[ticker]["Entry Price"]

    data.pop(ticker)

    with open("/Users/isaiahhoussou/Local Sites/Algo-Trading-New/backtesting/open_trades.json", "w") as json_file:
        # Write data to file
        json.dump(data, json_file, indent=4)

    return entry_price

def clear_files():
    with open("open_trades.json", "w") as json_file:
        # Write data to file
        json.dump({}, json_file, indent=4)
    with open("slopes.json", "w") as json_file:
        # Write data to file
        json.dump({}, json_file, indent=4)

def minutely_run(data, period, lookback, slope_threshold, tickers):
    slopes = {}

    for ticker in data:
        lookback_index =  np.argmin(data[ticker]["X"] <= data[ticker]["X"][-1] - lookback)
        trend = splrep(data[ticker]["X"][lookback_index:], data[ticker]["Y"][lookback_index:])
        slope = float(splev(data[ticker]["X"][-1], trend, der=1))

        slopes[ticker] = {"Slope": slope}

    with open("open_trades.json", "r") as json_file:
        # Load JSON data from file
        open_trades = json.load(json_file)

    for ticker in slopes:
        if slopes[ticker]["Slope"] > slope_threshold and ticker not in open_trades.keys():
            open_trade(ticker, data[ticker]["Y"][-1])

    with open("slopes.json", "r") as json_file:
        # Load JSON data from file
        old_slopes = json.load(json_file)

    profit = 0
    if old_slopes:
        for ticker in tickers:
            if (old_slopes[ticker]["Slope"] > 0 and slopes[ticker]["Slope"] < 0) and ticker in open_trades.keys():
                profit = data[ticker]["Y"][-1] - close_trade(ticker)

    with open("slopes.json", "w") as json_file:
        # Write data to file
        json.dump(slopes, json_file, indent=4)

    return profit



# aapl_data = unpack_data("AAPL", (2023, 10, 6), (2024, 3, 28))
# amd_data = unpack_data("AMD", (2023, 10, 6), (2024, 3, 28))
#
# minutely_run({"AAPL": {"X": aapl_data[0], "Y": aapl_data[1]},
#               "AMD": {"X": amd_data[0], "Y": amd_data[1]}}, 780, 1560, -1)

def clip_data_before_cutoff(data_dict, cutoff):
    clipped_data = {}

    for ticker, data in data_dict.items():
        # Find indices where X values are greater than or equal to cutoff
        indices = np.where(data['X'] <= cutoff)[0]

        # Clip X and Y arrays based on indices
        clipped_data[ticker] = {
            'X': data['X'][indices],
            'Y': data['Y'][indices]
        }

    return clipped_data
def run_backtest(tickers, start, end, end_minute, period, lookback, slope_threshold):
    data = {ticker: {"X": values[0], "Y": values[1]} for ticker, values in {ticker: unpack_data(ticker, start, end) for ticker in tickers}.items()}

    timepoints = np.arange(lookback, end_minute)

    profits = []
    for timepoint in timepoints:
        print(timepoint)

        profits.append(minutely_run(clip_data_before_cutoff(data, timepoint), period, lookback, slope_threshold, tickers))

    clear_files()

    return profits

s_and_p_stocks = pd.read_html(
    'https://en.wikipedia.org/wiki/List_of_S%26P_500_companies')[0]
tickers = s_and_p_stocks["Symbol"].tolist()

tickers_to_remove = ["CRWD", "GEV", "GDDY", "KKR", "SW"]

for ticker in tickers_to_remove:
    tickers.remove(ticker)

thresholds = [5e-6, 1e-5, 5e-5, 1e-4, 5e-4, 1e-3, 5e-3]

results = []

for i, threshold in enumerate(thresholds):
    print("Threshold " + str(i+1) + '/' + str(len(thresholds)))

    results.append(run_backtest(tickers[:10], (2023, 10, 6), (2024, 3, 28), 46528, 780, 3900, threshold))