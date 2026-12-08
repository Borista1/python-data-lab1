from itertools import combinations
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.proportion import proportions_ztest


def analyze(d):
    rng = np.random.default_rng(42)
    y = d.population.to_numpy(dtype=float)

    def medians(values):
        return np.array(
            [np.median(rng.choice(values, len(values))) for _ in range(2000)]
        )

    def interval(values):
        return np.percentile(values, [2.5, 97.5]).round(1).tolist()

    a, b = [
        d.loc[d.feature_code.eq(k), "population"].to_numpy(dtype=float)
        for k in ("PPLA", "PPL")
    ]
    groups = {
        k: d.loc[d.continent.eq(k), "population"] for k in ("Europe", "Asia", "Africa")
    }
    pairs = list(combinations(groups, 2))
    adjusted = multipletests(
        [mannwhitneyu(groups[i], groups[j]).pvalue for i, j in pairs], method="holm"
    )[1]
    recent = d.loc[d.modified.notna()].groupby(d.modified.ge("2010")).population
    successes = recent.agg(lambda x: x.ge(10000).sum())
    n = recent.size()
    proportions = successes / n
    num = d[["population", "lat", "lng", "dem", "name_length"]].astype(float)
    print(
        "Среднее, медиана, асимметрия, асимметрия log1p:",
        y.mean(),
        np.median(y),
        d.population.skew(),
        pd.Series(np.log1p(y)).skew(),
    )
    print("95% ДИ медианы:", interval(medians(y)))
    print(
        "PPLA − PPL, жители:",
        np.median(a) - np.median(b),
        "ДИ",
        interval(medians(a) - medians(b)),
        "p",
        mannwhitneyu(a, b).pvalue,
    )
    print("Краскел — Уоллис, p:", kruskal(*groups.values()).pvalue)
    print(
        pd.DataFrame(
            [
                (i, j, groups[i].median() - groups[j].median(), p)
                for (i, j), p in zip(pairs, adjusted)
            ],
            columns=["A", "B", "Δ медиан", "p Holm"],
        )
    )
    print(
        "После − до 2010, п. п.:",
        100 * proportions.diff().iloc[-1],
        "p",
        proportions_ztest(successes, n)[1],
    )
    print(
        "Пирсон\n",
        num.corr().round(2),
        "\nСпирмен\n",
        num.corr(method="spearman").round(2),
    )
    print(
        "Медианы по административному статусу\n",
        d.groupby("administrative").population.median(),
        "\nВнутри континентов\n",
        d.pivot_table(
            index="continent",
            columns="administrative",
            values="population",
            aggfunc="median",
        ),
    )
