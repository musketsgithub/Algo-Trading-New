#%%
#Import Relevant Modules
import json
import pandas as pd
import mplfinance as mpf
import numpy as np
import datetime
#%%
#Under discretion

import warnings
warnings.filterwarnings("ignore")
#%%
#Creating Price Representation and Critical Points
with open("data/AAPL_m.json", "r") as file:
    data = json.load(file)

df = pd.DataFrame(data)
df.rename(columns={'o': 'Open', 'c': 'Close', 'h': 'High', 'l': 'Low', 'v': 'Volume', 't': 'Date'}, inplace=True)
df['Date'] = pd.to_datetime(df['Date'], unit='ms')
df.set_index('Date', inplace=True)
df.index = df.index.tz_localize('UTC')
df.index = df.index.tz_convert('America/New_York')
df.index = df.index.tz_localize(None)
#%%
df

#%%








#%%
periods_in_day = 390
df["DoubleMovingAverage"] = df['Close'].rolling(2*periods_in_day).mean()
df["DoubleMovingAverage"] = df['DoubleMovingAverage'].rolling(2*periods_in_day).mean()
df["DoubleMovingAverage"] = df['DoubleMovingAverage'].shift(int(-1.5*periods_in_day))
df['Derivative'] =  df['DoubleMovingAverage'].diff()
df['SignChange'] = df['Derivative'] * df['Derivative'].shift(1)
df['SignChange'] = df['DoubleMovingAverage'].diff() * df['DoubleMovingAverage'].diff().shift(1)

change_points = df[df['SignChange']<0]
#
filtered_df = df.copy()
filtered_df = filtered_df.between_time('9:30', '16:00')

#%%
with open("data/AAPL_d.json", "r") as file:
    day_data = json.load(file)

day_data_df = pd.DataFrame(day_data)
day_data_df.rename(columns={'o': 'Open', 'c': 'Close', 'h': 'High', 'l': 'Low', 'v': 'Volume', 't': 'Date'}, inplace=True)
day_data_df['Date'] = pd.to_datetime(day_data_df['Date'], unit='ms').dt.date
day_data_df.set_index('Date', inplace=True)

#%%
bounces = []

for index, row in change_points.iterrows():
    date = index.date()

    if row["Derivative"]>0:
        type = "Support"
        extreme_price = day_data_df.loc[date]["Low"]
        price = min(day_data_df.loc[date]["Open"], day_data_df.loc[date]["Close"])
    else:
        type = "Resistance"
        extreme_price = day_data_df.loc[date]["High"]
        price = max(day_data_df.loc[date]["Open"], day_data_df.loc[date]["Close"])

    bounces.append({"Date": index, "Type": type, "Price": price, "Extreme Price": extreme_price, "Instant Price": row["Close"]})

bounces = pd.DataFrame(bounces)
bounces.set_index("Date", inplace=True)

#%%
# index = datetime.date(2019,2,21)
# end_date = datetime.date(2024,2,20)

index = datetime.date(2023,3,23)
end_date = datetime.date(2023,3,23)

successes = 0
failures = 0

gains = []

while index <= end_date:
    try:
        price = day_data_df.loc[index]["Close"]
    except:
        index += datetime.timedelta(days=1)
        continue

    current_time = pd.to_datetime(datetime.datetime.combine(index, datetime.time(16,0))) - datetime.timedelta(minutes=1)

    try:
        if(df.index.get_loc(current_time) - int(1.5 * periods_in_day) < 0):
            index += datetime.timedelta(days=1)
            continue
        recent_price_rep = df.iloc[df.index.get_loc(current_time) - int(1.5 * periods_in_day)]
    except:
        index += datetime.timedelta(days=1)
        continue

    current_derivative = recent_price_rep["Derivative"]
    if current_derivative>0:
        index += datetime.timedelta(days=1)
        continue

    sample_bounces = []

    filtered_bounces = bounces[:recent_price_rep.name][bounces["Type"] != "Resistance"].iloc[::-1]
    percentage_diff = (filtered_bounces["Price"] - price) / price
    first_bounce_outside_range = percentage_diff[percentage_diff < -0.01].first_valid_index()

    if first_bounce_outside_range:
        filtered_bounces = bounces.loc[(bounces.index > first_bounce_outside_range) & (bounces.index < recent_price_rep.name) & (bounces["Type"] != "Resistance")]
    else:
        filtered_bounces = bounces.loc[(bounces.index < recent_price_rep.name) & (bounces["Type"] != "Resistance")]

    try:
        lowest_bounce_index = filtered_bounces["Price"].idxmin()
    except:
        index += datetime.timedelta(days=1)
        continue
    lowest_bounce_price = bounces.loc[lowest_bounce_index]["Price"]

    for bounce_index, bounce_row in filtered_bounces.iterrows():
        if (bounce_row["Price"] - lowest_bounce_price)/price < 0.01:
            sample_bounces.append(bounce_index)

    if filtered_df.loc[lowest_bounce_index: current_time, "Low"].min() < bounces.loc[lowest_bounce_index]["Extreme Price"]:
        index += datetime.timedelta(days=1)
        continue

    stop_loss = bounces.loc[lowest_bounce_index]["Extreme Price"]

    try:
        first_positive_derivative_time = df.loc[(df.index >= current_time) & (df['Derivative'] > 0)].index[0]
    except:
        first_positive_derivative_time = None

    for i, bounce in enumerate(sample_bounces):

        def calculate_trading_seconds_delta(start, end):
            total_delta = datetime.timedelta(0)

            start_date = start.date()
            end_date = end.date()

            current_date = start_date

            while current_date <= end_date:
                if current_date not in day_data_df.index:
                    current_date += datetime.timedelta(days=1)
                    continue

                if start_date == end_date:
                    total_delta += end - start
                    current_date += datetime.timedelta(days=1)
                    continue

                if current_date == start_date:
                    total_delta += pd.Timestamp(datetime.datetime.combine(start_date, datetime.time(20))) - start
                    current_date += datetime.timedelta(days=1)
                    continue

                if current_date == end_date:
                    total_delta += end - pd.Timestamp(datetime.datetime.combine(end_date, datetime.time(4)))
                    current_date += datetime.timedelta(days=1)
                    continue

                if current_date != start_date and current_date != end_date:
                    total_delta += datetime.timedelta(hours=16)
                    current_date += datetime.timedelta(days=1)
                    continue

            return total_delta.total_seconds()

        bounce_price = bounces.loc[bounce]["Price"]
        bounce_extreme_price = bounces.loc[bounce]["Extreme Price"]


        left_bound = None
        right_bound = None

        if (i>0):
            left_bound = bounces[sample_bounces[i-1] : bounce]["Instant Price"].idxmax()
        else:
            filtered_bounces = bounces[(bounces.loc[bounces.index]["Instant Price"] < bounce_extreme_price) & (bounces.index < bounce)].iloc[::-1]
            if not filtered_bounces.empty:
                left_limit = filtered_bounces.first_valid_index()
                left_bound = bounces[left_limit : bounce]["Instant Price"].idxmax()
            else:
                left_bound = bounces[: bounce]["Instant Price"].idxmax()

        if (i < len(sample_bounces)-1):
            right_bound = bounces[bounce : sample_bounces[i+1]]["Instant Price"].idxmax()
        else:
            filtered_bounces = bounces[(bounces.loc[bounces.index]["Instant Price"] < bounce_extreme_price) & (bounces.index > bounce)]
            if not filtered_bounces.empty:
                right_limit = filtered_bounces.first_valid_index()
                right_bound = bounces[bounce : right_limit]["Instant Price"].idxmax()
            else:
                right_bound = bounces[bounce :]["Instant Price"].idxmax()

        left_bound_short = None
        right_bound_short = None

        filtered_points = df.loc[left_bound:bounce][(df['Close'] - bounce_price) / price > 0.01].iloc[::-1]
        if not filtered_points.empty:
            left_bound_short = filtered_points.first_valid_index()
        if not left_bound_short or left_bound_short < left_bound:
            left_bound_short = left_bound

        filtered_points = df.loc[bounce : right_bound][(df['Close'] - bounce_price) / price > 0.01]
        if not filtered_points.empty:
            right_bound_short = filtered_points.first_valid_index()
        if not right_bound_short or right_bound_short > right_bound:
            right_bound_short = right_bound

        bounce_price_left_long = df.loc[left_bound]["Close"] - bounce_price
        bounce_time_left_long = calculate_trading_seconds_delta(left_bound, bounce)

        bounce_price_right_long = df.loc[right_bound]["Close"] - bounce_price
        bounce_time_right_long = calculate_trading_seconds_delta(bounce, right_bound)

        bounce_price_left_short = df.loc[left_bound_short]["Close"] - bounce_price
        bounce_time_left_short = calculate_trading_seconds_delta(left_bound_short, bounce)

        bounce_price_right_short = df.loc[right_bound_short]["Close"] - bounce_price
        bounce_time_right_short = calculate_trading_seconds_delta(bounce, right_bound_short)

        bounce_volume = df.loc[left_bound_short : right_bound_short, "Volume"].sum()

        bounce_date = bounce.date()
        bounce_date_minus_nine_days = day_data_df.index[day_data_df.index.get_loc(bounce.date())-9]
        ten_day_window_length = calculate_trading_seconds_delta(pd.Timestamp(datetime.datetime.combine(bounce_date_minus_nine_days, datetime.time(4))),
                                                              pd.Timestamp(datetime.datetime.combine(bounce.date(),datetime.time(20))))
        ten_day_window_volume = day_data_df.loc[bounce_date_minus_nine_days : bounce_date, "Volume"].sum()
        average_volume_per_second = ten_day_window_volume / ten_day_window_length
        bounce_volume_per_second = bounce_volume/(bounce_time_left_short + bounce_time_right_short)
        relative_volume_per_second = bounce_volume_per_second / average_volume_per_second

        print("Date: " + str(index))
        print("Bounce: " + str(bounce))
        print("Left Bound: " + str(left_bound))
        print("Right Bound: " + str(right_bound))
        print("Left Bound Short: " + str(left_bound_short))
        print("Right Bound Short: " + str(right_bound_short))
        print("Average Volume Per Second: " + str(average_volume_per_second))
        print("Bounce Volume Per Second: " + str(bounce_volume_per_second))
        print("Relative Volume Per Second: " + str(relative_volume_per_second))
        print('\n')


    if first_positive_derivative_time != None:
        if filtered_df.loc[current_time : first_positive_derivative_time, "Low"].min() > stop_loss:
            # print("Success", sample_bounces, index)
            exit_time = bounces[bounces.index > first_positive_derivative_time].index[0]
            earliest_exit_chance = df.iloc[df.index.get_loc(exit_time) + int(1.5 * periods_in_day)].name
            exit_price = filtered_df[filtered_df.index > earliest_exit_chance].iloc[0]["Open"]
            # print("Gain: " + str(exit_price - price))
            successes += 1

            gains.append(exit_price - price)

        else:
            # print("Failure", sample_bounces, index)
            exit_price = filtered_df.loc[current_time : first_positive_derivative_time][filtered_df["Low"] < stop_loss].iloc[0]["Open"]
            # print("Gain: " + str(exit_price - price))
            failures += 1

            gains.append(exit_price - price)

    index = index + datetime.timedelta(days=1)

success_rate = successes/(successes+failures)
print(success_rate)
print(successes+failures)
print(sum(gains))