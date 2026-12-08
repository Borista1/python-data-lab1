import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from statsmodels.tsa.seasonal import seasonal_decompose
from statsmodels.graphics.tsaplots import plot_acf


def analyze(d):
    by_month = d.dropna(subset=["modified"]).set_index("modified").sort_index()
    series = by_month.resample("MS").size().iloc[1:-1]
    train, test = series.iloc[:-6], series.iloc[-6:]
    forecast = pd.DataFrame(
        {
            "факт": test,
            "последнее": train.iloc[-1],
            "сезонный": train.iloc[-12:-6].to_numpy(),
        },
        index=test.index,
    )
    forecast.plot(title="Прогноз на шесть полных месяцев", ylabel="Количество записей")
    print(forecast)
    print("MAE, записей за месяц", forecast.iloc[:, 1:].sub(test, axis=0).abs().mean())
    smooth = pd.DataFrame(
        {
            "число": series,
            "среднее": series.rolling(6).mean(),
            "медиана": series.rolling(6).median(),
            "EWMA": series.ewm(alpha=0.3).mean(),
        }
    )
    smooth.plot(title="Последние обновления записей выборки", ylabel="Количество")
    parts = seasonal_decompose(series, period=12)
    parts.plot()
    residual = parts.resid.dropna()
    distance = (residual - residual.median()).abs()
    print(
        "Наибольшие отклонения остатка",
        residual[distance.gt(3 * 1.4826 * distance.median())].abs().nlargest(5),
    )
    jump = series.rolling(6).mean().shift(-6) - series.rolling(6).mean()
    print("Кандидат в перелом", jump.abs().idxmax(), "Δ", jump.loc[jump.abs().idxmax()])
    plot_acf(series.diff().dropna(), lags=24)
    top = by_month.continent.value_counts().head(3).index
    monthly = (
        by_month.groupby([pd.Grouper(freq="MS"), "continent"])
        .size()
        .unstack(fill_value=0)
    )
    monthly[top].reindex(series.index, fill_value=0).div(monthly[top].sum()).plot(
        title="Доля обновлений каждого континента по месяцам", ylabel="Доля"
    )
    plt.show()
