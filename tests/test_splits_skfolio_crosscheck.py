"""Bagimsiz capraz kontrol: backtest.splits.make_folds, skfolio WalkForward ile ayni fold sinirlarini uretmeli.

skfolio yalnizca gelistirme/test bagimliligidir (pyproject [dev]); uretim kodunda kullanilmaz.

Esleme (skfolio 1.17, expand_train=True, purged_size = atlanan ornek sayisi):
- bizim ilk test gunu = min_train; egitim son gunu = min_train - purge (dahil) -> egitim uzunlugu min_train - purge + 1
- aradaki atlanan gun sayisi = purge - 1 -> purged_size = purge - 1
- test blogu = retrain_every_days
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

skfolio_ms = pytest.importorskip("skfolio.model_selection")

from bist_tahmin.backtest.splits import make_folds  # noqa: E402


@pytest.mark.parametrize(
    "n, min_train, every, purge, horizon",
    [
        (120, 30, 10, 5, 3),
        (200, 40, 7, 1, 1),
        (150, 25, 20, 10, 5),
        (90, 20, 6, 2, 2),
        (61, 15, 15, 4, 4),
    ],
)
def test_make_folds_matches_skfolio_walk_forward(n, min_train, every, purge, horizon):
    days = pd.bdate_range("2024-01-01", periods=n)
    ours = make_folds(
        days,
        horizon_days=horizon,
        purge_days=purge,
        min_train_days=min_train,
        retrain_every_days=every,
    )
    full_ours = [f for f in ours if len(f.test_dates) == every]

    cv = skfolio_ms.WalkForward(
        train_size=min_train - purge + 1,
        test_size=every,
        purged_size=purge - 1,
        expand_train=True,
    )
    theirs = [(tr, te) for tr, te in cv.split(np.zeros((n, 1)))]
    full_theirs = [(tr, te) for tr, te in theirs if len(te) == every]

    assert len(full_theirs) == len(full_ours)
    for f, (tr, te) in zip(full_ours, full_theirs):
        assert tr[0] == 0
        assert tr[-1] == days.get_loc(f.train_end)
        assert list(te) == [days.get_loc(d) for d in f.test_dates]
        # Bizim kuralimiz: egitim ile test arasinda tam purge - 1 gun bosluk.
        assert te[0] - tr[-1] - 1 == purge - 1
