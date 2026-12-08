import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans, DBSCAN
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score, adjusted_rand_score
from sklearn.preprocessing import StandardScaler


def analyze(d):
    cols = ["lat", "lng", "name_length", "words", "administrative"]
    sample = d.sample(min(5000, len(d)), random_state=42)
    X = StandardScaler().fit_transform(sample[cols])
    scores = []
    for k in range(2, 11):
        model = KMeans(k, n_init=10, random_state=42).fit(X)
        scores.append(
            (
                k,
                model.inertia_,
                silhouette_score(X, model.labels_, sample_size=1200, random_state=42),
            )
        )
    scores = pd.DataFrame(scores, columns=["k", "inertia", "silhouette"]).set_index("k")
    print(scores)
    k = int(scores.silhouette.idxmax())
    labels = KMeans(k, n_init=10, random_state=42).fit_predict(X)
    eps = 0.4
    while True:
        density = DBSCAN(eps=eps, min_samples=7).fit_predict(X)
        if (density == -1).mean() <= 0.2:
            break
        eps *= 1.25
    print(
        "DBSCAN: eps, кластеров, доля шума",
        eps,
        len(set(density) - {-1}),
        (density == -1).mean(),
    )
    means = sample[cols].groupby(labels).mean()
    means["описание"] = [
        f"{'север' if r.lat>=0 else 'юг'}, {'восток' if r.lng>=0 else 'запад'}, {r.words:.1f} слова, {r.administrative:.0%} адм. центров"
        for _, r in means.iterrows()
    ]
    print(means.to_string())
    again = KMeans(k, n_init=10, random_state=17).fit_predict(X)
    print("Согласие при смене seed (ARI)", adjusted_rand_score(labels, again))
    scores.plot(subplots=True, title="Подбор числа кластеров")
    xy = PCA(2).fit_transform(X)
    plt.figure()
    plt.scatter(*xy.T, c=labels, s=4, cmap="tab10")
    plt.xlabel("PC1")
    plt.ylabel("PC2")
    plt.title("Населённые пункты в проекции PCA")
    plt.show()
