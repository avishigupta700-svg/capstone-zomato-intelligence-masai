import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


class ItemRecommender:
    def fit(self, ratings):
        matrix = ratings.pivot(
            index="user_id", columns="restaurant_id", values="rating"
        ).reindex(columns=range(1, 81))
        self.global_mean = ratings.rating.mean()
        self.means = matrix.mean(axis=1)
        self.centered = matrix.sub(self.means, axis=0)
        self.similarity = cosine_similarity(self.centered.fillna(0).to_numpy().T)
        return self

    def predict(self, user, item):
        if user not in self.means:
            return self.global_mean
        row = self.centered.loc[user].dropna()
        sim = self.similarity[item - 1, row.index.to_numpy() - 1]
        usable = np.flatnonzero(sim > 0)
        nearest = usable[np.argsort(-sim[usable], kind="stable")[:10]]
        if not len(nearest):
            return self.means[user]
        return (
            self.means[user]
            + np.dot(sim[nearest], row.to_numpy()[nearest]) / abs(sim[nearest]).sum()
        )

    def recommend(self, user, k=5):
        unknown = self.centered.loc[user].index[self.centered.loc[user].isna()]
        candidates = [(int(i), self.predict(user, i)) for i in unknown]
        return sorted(candidates, key=lambda p: (-round(p[1], 6), p[0]))[:k]
