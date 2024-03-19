#%%
#Import Relevant Modules
import config
import json
import requests
import os
#%%
headers = {"Authorization": "Bearer " + config.API_KEY}
#%%

#Get All Tickers For NYSE, NASDAQ, and AMEX

tickers = []

for exchange in "XNAS", "XNYS", "XASE":
    url = f"https://api.polygon.io/v3/reference/tickers?exchange={exchange}&active=true&limit=1000&apiKey=pJTrtdGQK6b_0NtOpa5gi_PK82zeIuI6"
    while True:
        stocks_json = json.loads(requests.get(url, headers=headers).text)

        for stock in stocks_json["results"]:
            tickers.append(stock["ticker"])

        if "next_url" in stocks_json:
            url = stocks_json["next_url"]
        else:
            break

#Write to file
with open("tickers.json", "w") as file:
    json.dump(tickers, file)

#%%
#Open Tickers List
with open("tickers.json", "r") as file:
    tickers = json.load(file)


path = os.path.join(os.getcwd(), "data")
if not os.path.exists(path):
    os.makedirs(path)

#Cultivate Data for Select Stocks
for ticker in ["AAPL"]:
    print(ticker)

    minute_data = []

    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/minute/2019-02-20/2024-02-20?adjusted=true&sort=asc&limit=50000&apiKey=pJTrtdGQK6b_0NtOpa5gi_PK82zeIuI6"
    while True:
        aggregate_bars = json.loads(requests.get(url, headers=headers).text)

        if aggregate_bars["resultsCount"] == 0:
            break

        for bar in aggregate_bars["results"]:
            minute_data.append({"v": bar["v"], "o": bar["o"], "c": bar["c"], "h": bar["h"], "l": bar["l"], "t":bar["t"]})

        if "next_url" in aggregate_bars:
            url = aggregate_bars["next_url"]
        else:
            file_name = ticker + "_m.json"
            file_path = os.path.join(path, file_name)

            with open(file_path, "w") as file:
                json.dump(minute_data, file)
            break

    day_data = []

    url = f"https://api.polygon.io/v2/aggs/ticker/{ticker}/range/1/day/2019-02-20/2024-02-20?adjusted=true&sort=asc&limit=50000&apiKey=pJTrtdGQK6b_0NtOpa5gi_PK82zeIuI6"
    while True:
        aggregate_bars = json.loads(requests.get(url, headers=headers).text)

        if aggregate_bars["resultsCount"] == 0:
            break

        for bar in aggregate_bars["results"]:
            day_data.append({"v": bar["v"], "o": bar["o"], "c": bar["c"], "h": bar["h"], "l": bar["l"], "t":bar["t"]})

        if "next_url" in aggregate_bars:
            url = aggregate_bars["next_url"]
        else:
            file_name = ticker + "_d.json"
            file_path = os.path.join(path, file_name)

            with open(file_path, "w") as file:
                json.dump(day_data, file)
            break