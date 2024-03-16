#%%
#Import Relevant Modules
import ast

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import datetime
from scipy.interpolate import UnivariateSpline
import numpy as np
#%%
from pygam import (s as s_gam,
l as l_gam,
f as f_gam,
LinearGAM,
LogisticGAM,
GAM)
from sklearn.metrics import mean_squared_error
#%%

#Solely for Plotting and Visualization Purposes
start_date = datetime.date(2023,3,1)
end_date = datetime.date(2023,3,2)
zoomed_df = df[start_date:end_date]
#%%
start_hour, start_minute = 4, 0  # Start at 4:00 AM
end_hour, end_minute = 20, 0  # End at 8:00 PM

# Generate a DataFrame with every minute within trading hours for each day in your data
all_trading_days = np.unique(zoomed_df.index.date)
all_minutes = []

for day in all_trading_days:
    start_datetime = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=start_hour, minute=start_minute)
    end_datetime = pd.Timestamp(year=day.year, month=day.month, day=day.day, hour=end_hour, minute=end_minute)
    trading_day_minutes = pd.date_range(start_datetime, end_datetime, freq='T')  # 'T' for minutely frequency
    all_minutes.extend(trading_day_minutes)

# This is your complete series of trading minutes
complete_trading_minutes = pd.Series(all_minutes)

datetime_to_index = {time: idx for idx, time in enumerate(complete_trading_minutes)}
x = zoomed_df.index.map(lambda x: datetime_to_index.get(x))
y = zoomed_df['Close'].values
y_log_transformed = np.log(y)
#%%
x = np.array(x)

# lambda_value = 1e1
# gam = LinearGAM(lam=lambda_value, n_splines=len(x))
# gam.fit(x.reshape((-1,1)), y_log_transformed)
#
fig, ax = plt.subplots()
# ax.scatter(x, y, s=3, label='Original Data')  # Original data points
# ax.plot(x, np.exp(gam.predict(x.reshape((-1,1)))), color = 'red')  # Spline curve

ax.plot(x[:-1], np.diff(y_log_transformed), color = 'red')  # Log returns

#%%
from sklearn.linear_model import LinearRegression

def relationship(x, function, std_dev):
  y_true = eval(function)

  y_data = np.copy(y_true)

  y_data += np.random.normal(0, std_dev, len(x))

  return y_true, y_data


x = np.linspace(0, 10, num=500)

# y_true, y_data = relationship(x, "np.sisn(x) + 0.25 * np.sin(4 * x)", 0.3)
y_true, y_data = relationship(x, "np.sin(x) + 0.2*np.sin(5 * x)", 0.05)

y_general = relationship(x, "np.sin(x)", 0)[0]

lambda_value = 0

gam = LinearGAM(lam=lambda_value, n_splines=len(x))
gam.fit(x.reshape((-1,1)), y_data)

fig, ax = plt.subplots()
ax.scatter(x, y_data, s=10, label="data", alpha=0.1)
ax.plot(x, gam.predict(x.reshape((-1,1))), color='green') #Approximation
ax.plot(x, y_true, color='red') #True relationship
ax.plot(x, y_general, color='purple') #General relationship
#%%
from sklearn.model_selection import KFold

lambda_search_space = np.logspace(-5, 10, 100)

errors = []

for value in lambda_search_space:
    print("Lambda Value: " + str(value))

    kf = KFold(n_splits=2, shuffle=True, random_state=42)
    mse_values = []

    for train_index, test_index in kf.split(x):
        x_train, x_test = x[train_index], x[test_index]
        y_train, y_test = y_general[train_index], y_general[test_index]

        gam = LinearGAM(lam=value, n_splines = len(x_train))
        gam.fit(x_train.reshape((-1, 1)), y_train)
        y_pred = gam.predict(x_test.reshape((-1, 1)))

        mse = mean_squared_error(y_test, y_pred)
        mse_values.append(mse)

    avg_mse = np.mean(mse_values)
    print("Average MSE:", avg_mse)

    errors.append(avg_mse)
#%%
fig, ax = plt.subplots()

ax.set_xscale('log')
#
# ax.plot(lambda_search_space[:-2], np.diff(np.diff(errors)), color='red') #second derivative
# ax.plot(lambda_search_space[:-1], np.diff(errors), color='red') #first derivative
ax.plot(lambda_search_space, errors, color='red') #lambda vs error plot