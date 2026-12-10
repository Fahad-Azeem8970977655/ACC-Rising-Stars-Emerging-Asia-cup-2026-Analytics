import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS

D = page_setup("Par & Projection Lab", "📐", "What is a par score at every over, and how well can anyone project the final total?")
B, I = D["balls"], D["innings"]
B1 = B[B.innings == 1]
mids = sorted(B1.match_id.unique())
if len(mids) < 6:
    st.info("This page needs at least six first innings; widen the stage filter.")
    st.stop()
st.caption("First innings only. If an innings ended before the 50th over its final score is carried forward. With about 15 innings, treat every curve as a guide to this event, not a law.")

S = np.zeros((len(mids), 50))
W = np.zeros((len(mids), 50))
for r, m in enumerate(mids):
    g = B1[B1.match_id == m].groupby("over").agg(s=("team_score", "max"), w=("team_wickets", "max")).reindex(range(1, 51)).ffill().fillna(0)
    S[r], W[r] = g.s.values, g.w.values
final = S[:, -1]
info = I[(I.innings == 1) & I.match_id.isin(mids)].set_index("match_id").loc[mids]
names = [f"{short(t)} v {short(o)}" for t, o in zip(info.team, info.opp)]
won = info.won.values.astype(bool)
ov = np.arange(1, 51)
par, q25, q75 = np.median(S, axis=0), np.percentile(S, 25, axis=0), np.percentile(S, 75, axis=0)

ks = np.arange(5, 46)
naive_err = np.array([S[:, k - 1] / k * 50 - final for k in ks])             # rows: over, cols: innings
mae_naive = np.abs(naive_err).mean(axis=1)
r2 = np.array([np.corrcoef(S[:, k - 1], final)[0, 1] ** 2 for k in ks])


def loo_mae(k):
    X = np.column_stack([np.ones(len(mids)), S[:, k - 1], W[:, k - 1]])
    errs = []
    for i in range(len(mids)):
        tr = np.arange(len(mids)) != i
        beta = np.linalg.lstsq(X[tr], final[tr], rcond=None)[0]
        errs.append(abs(X[i] @ beta - final[i]))
    return float(np.mean(errs))


mae_w = np.array([loo_mae(k) for k in ks]) if len(mids) >= 8 else None
k20 = list(ks).index(20)
first80 = next((int(k) for k, v in zip(ks, r2) if v >= 0.8), None)
kpi_row([("📐", "First innings analysed", len(mids)), ("🎯", "Par after 10 | 20 | 30 | 40 overs", f"{par[9]:.0f} | {par[19]:.0f} | {par[29]:.0f} | {par[39]:.0f}"),
         ("🏁", "Median final total", f"{np.median(final):.0f}"), ("❌", "Run-rate projection error at over 20", f"{mae_naive[k20]:.0f} runs"),
         ("🔮", "Score explains 80% of the total from", f"over {first80}" if first80 else "never within 45 overs")])

takeaways([f"Par in this event is <b>{par[9]:.0f}</b> after 10 overs, <b>{par[19]:.0f}</b> after 20, <b>{par[29]:.0f}</b> after 30 and <b>{par[39]:.0f}</b> after 40; the median final total is <b>{np.median(final):.0f}</b>.",
           f"Projecting the total from the current run rate was out by <b>{mae_naive[list(ks).index(10)]:.0f}</b> runs on average at over 10 and <b>{mae_naive[k20]:.0f}</b> at over 20, "
           f"shrinking to <b>{mae_naive[list(ks).index(40)]:.0f}</b> by over 40."])


def c1():
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=np.r_[ov, ov[::-1]], y=np.r_[q75, q25[::-1]], fill="toself", fillcolor="rgba(29,43,90,0.12)", line=dict(width=0), name="Middle half of innings", hoverinfo="skip"))
    for r in range(len(mids)):
        fig.add_trace(go.Scatter(x=ov, y=S[r], mode="lines", name=("Defended" if won[r] else "Lost") + f": {names[r]}", showlegend=False,
                                 line=dict(color="#3E9B4F" if won[r] else "#DE232D", width=1), opacity=0.55))
    fig.add_trace(go.Scatter(x=ov, y=par, mode="lines", name="Par (median)", line=dict(color="#1D2B5A", width=4)))
    fig.update_layout(title="Par score by over (green = innings whose team won, red = lost)", xaxis_title="Over", yaxis_title="Team score")
    d, lo = S[won, 19].mean() if won.any() else np.nan, S[~won, 19].mean() if (~won).any() else np.nan
    return fig, f"At over 20, winning first innings averaged {d:.0f} against {lo:.0f} for losing ones (par {par[19]:.0f}): the gap is already visible by halfway."


def c2():
    diff = S - par
    order = np.argsort(final)
    fig = go.Figure(go.Heatmap(z=diff[order], x=ov, y=[names[i] for i in order], colorscale="RdBu", zmid=0, colorbar=dict(title="Runs vs par")))
    fig.update_layout(title="Ahead or behind par, over by over (blue = ahead)", xaxis_title="Over", yaxis_title="", yaxis_autorange="reversed")
    ahead = (S > par).mean(axis=1) * 100
    return fig, f"Winning first innings spent {ahead[won].mean():.0f}% of overs ahead of par; losing ones {ahead[~won].mean():.0f}%." if won.any() and (~won).any() else "All first innings had the same result."


def c3():
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=ks, y=mae_naive, mode="lines", name="Current run rate x 50 overs", line=dict(color="#DE232D", width=3)))
    if mae_w is not None:
        fig.add_trace(go.Scatter(x=ks, y=mae_w, mode="lines", name="Score + wickets lost (tested on unseen innings)", line=dict(color="#2673A4", width=3)))
    fig.update_layout(title="How wrong is the projected total? Average error by over", xaxis_title="Over at which the projection is made", yaxis_title="Average error (runs)")
    if mae_w is None:
        return fig, "Too few innings to test a wickets-aware projection; the run-rate projection error is shown."
    better = mae_w[k20] < mae_naive[k20]
    return fig, (f"At over 20 the run-rate projection misses by {mae_naive[k20]:.0f} runs; a score-plus-wickets projection, tested on innings it had not seen, misses by {mae_w[k20]:.0f}. "
                 + ("Wickets in hand improve the projection." if better else "With this few innings, adding wickets does not beat the simple run rate."))


def c4():
    fig = go.Figure(go.Scatter(x=ks, y=r2 * 100, mode="lines", line=dict(color="#5B2C83", width=3)))
    fig.add_hline(y=80, line_dash="dot", annotation_text="80%")
    fig.update_layout(title="How much of the final total is already decided? (share of variation explained)", xaxis_title="Over", yaxis_title="Variation in final totals explained by the score so far (%)", yaxis_range=[0, 100])
    return fig, f"After 10 overs the score explains {r2[list(ks).index(10)] * 100:.0f}% of the differences in final totals, after 20 overs {r2[k20] * 100:.0f}%, after 30 overs {r2[list(ks).index(30)] * 100:.0f}%."


def c5():
    x = S[:, 9]
    b1, b0 = np.polyfit(x, final, 1)
    r = np.corrcoef(x, final)[0, 1]
    fig = px.scatter(x=x, y=final, text=names, color=np.where(won, "Defended", "Lost"), color_discrete_map={"Defended": "#3E9B4F", "Lost": "#DE232D"})
    xs = np.array([x.min(), x.max()])
    fig.add_trace(go.Scatter(x=xs, y=b0 + b1 * xs, mode="lines", line=dict(color="black", dash="dash"), showlegend=False))
    fig.update_traces(textposition="top center", selector=dict(mode="markers+text"))
    fig.update_layout(title="The Powerplay and the total: score after 10 overs vs final score", xaxis_title="Score after 10 overs", yaxis_title="Final score")
    return fig, f"Each extra run after 10 overs was worth {b1:.1f} runs in the final total (r = {r:.2f}, {len(x)} innings)."


def c6():
    ahead = (S > par).mean(axis=1) * 100
    d = pd.DataFrame({"inn": names, "ahead": ahead, "res": np.where(won, "Defended", "Lost")}).sort_values("ahead")
    fig = px.bar(d, x="ahead", y="inn", orientation="h", color="res", color_discrete_map={"Defended": "#3E9B4F", "Lost": "#DE232D"}, text=d.ahead.map(lambda v: f"{v:.0f}%"))
    fig.update_layout(title="Share of overs spent ahead of par, innings by innings", xaxis_title="% of overs ahead of par", yaxis_title="")
    return fig, f"{d.iloc[-1].inn} led par for {d.iloc[-1].ahead:.0f}% of its overs; {d.iloc[0].inn} for {d.iloc[0].ahead:.0f}%."


block("1. Par by over, with every first innings", c1, height=440)
block("2. Ahead or behind par", c2, height=440)
l, r = st.columns(2)
with l:
    block("3. How wrong is a projected total?", c3, height=400)
with r:
    block("4. When is the total decided?", c4, height=400)
l, r = st.columns(2)
with l:
    block("5. The Powerplay and the total", c5, height=420)
with r:
    block("6. Who stayed ahead of par?", c6, height=420)
