"""Reprice fixed-window contracts and check the published cash flows offline."""
from pathlib import Path

import numpy as np
import pandas as pd

from model import TICK, degree, normals, pay, price, quotes, simulate

ROOT = Path(__file__).resolve().parents[1]


def table(name):
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


def equal(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-5, rtol=1e-9)


def panel():
    daily = pd.read_csv(ROOT / "data" / "era5_daily.csv", parse_dates=["date"])
    dates = pd.date_range("1960-01-01", "2025-12-31")
    expected = dates[dates.month.isin([6, 7, 8])]
    assert pd.DatetimeIndex(daily.date).equals(expected)
    assert daily.era5_c.between(5, 45).all()
    return daily.era5_c.to_numpy().reshape(66, 92)


def reprice(temperatures, year):
    """Use only complete summers preceding the contract year."""
    stop = year - 1960
    if not 25 <= stop <= len(temperatures):
        raise ValueError("The estimate requires 25 completed summers.")
    model, kc, kp, draws = quotes(temperatures[stop - 25:stop], year)
    rows = []
    for method, index in draws.items():
        call, collar = pay(index, kc, kp)
        rows.append(dict(model=method, k_call=kc, k_put=kp,
                         mean_cdd=index.mean(), p_call=(call > 0).mean(),
                         call_fair=call.mean(), collar_fair=collar.mean(),
                         call_quote=price(call), collar_quote=price(collar)))
    return model, pd.DataFrame(rows).set_index("model")


def check():
    temp = panel()
    annual = table("annual_basis").set_index("year")
    assert annual.index.tolist() == list(range(1980, 2026))
    equal(degree(temp[20:]), annual.era5_cdd)
    equal(annual.era5_cdd - annual.station_cdd18, annual.basis)

    prices = table("pricing").set_index(["year", "model"])
    trades = table("settlement").set_index("year")
    assert len(prices) == 44 and trades.index.tolist() == list(range(2016, 2026))
    for year in range(2016, 2027):
        model, calculated = reprice(temp, year)
        saved = prices.loc[year].loc[calculated.index, calculated.columns]
        equal(calculated.to_numpy(), saved.to_numpy())
        q = calculated.loc["OU_plus"]
        if year <= 2025:
            trade = trades.loc[year]
            index = annual.loc[year, "era5_cdd"]
            equal([index, q.call_fair, q.call_quote, q.collar_quote],
                  [trade.archive_cdd, trade.call_fair, trade.call_quote, trade.collar_quote])
            equal(pay(index, q.k_call, q.k_put), [trade.archive_payout, trade.archive_collar])

    seller = table("seller").set_index("model")
    paid = trades.archive_payout.sum()
    for method, row in seller.iterrows():
        past = prices.xs(method, level="model").loc[2016:2025]
        pure, loaded = past.call_fair.sum(), past.call_quote.sum()
        equal([paid, pure, loaded, paid / pure, paid / loaded],
              [row.call_paid, row.call_fair, row.quoted, row.pure_lr, row.quoted_lr])
        equal(past.collar_quote.sum() - trades.archive_collar.sum(), row.collar_short_pnl)

    buyer = table("buyer").set_index("year")
    assert buyer.index.equals(trades.index)
    budget = annual.loc[2006:2015, "station_cdd24"].mean()
    loss = (annual.loc[2016:2025, "station_cdd24"] - budget) * TICK
    equal(loss, buyer.loss)
    hedges = table("hedges").query("base == 24 and units == 1").set_index("product")
    for product, claims in [("call", trades.archive_payout), ("collar", trades.archive_collar)]:
        net = loss + trades[product + "_quote"] - claims
        equal(net, buyer["loss_" + product])
        h = hedges.loc[product.title()]
        # With ten summers the empirical worst 5% is the largest annual loss.
        equal([net.std(), 1 - net.std() / loss.std(), 1 - net.max() / loss.max()],
              [h.sd1, h.sd_cut, h.es_cut])

    stress = table("stress").set_index("case")
    for case, scale, shift in [("base", 1, 0), ("sigma120", 1.2, 0), ("warm1C", 1, 1)]:
        paths = simulate(model, normals(2026), scale=scale) + shift
        claim = pay(degree(paths), q.k_call, q.k_put)[0]
        row = stress.loc[case]
        equal([claim.mean(), (claim > 60000 + q.call_quote).mean()], [row.mean_call, row.breach])

    print(f"2026 call pure / loaded, collar loaded (CNY): "
          f"{q.call_fair:,.0f} / {q.call_quote:,.0f}, {q.collar_quote:,.0f}")
    print(f"2016–2025 call loss ratios, pure / loaded: "
          f"{seller.at['OU_plus', 'pure_lr']:.1%} / {seller.at['OU_plus', 'quoted_lr']:.1%}")
    print("Verified 44 prices, 10 settlements, buyer and seller cash flows, and 3 stress scenarios.")


if __name__ == "__main__":
    check()
