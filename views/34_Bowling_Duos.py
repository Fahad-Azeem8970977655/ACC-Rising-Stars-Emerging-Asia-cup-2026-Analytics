import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS

D = page_setup("Bowling Duos", "🤼", "Which pairs of bowlers worked the two ends together, and did they beat the sum of their parts?")
B, M = D["balls"], D["matches"]
st.caption("A duo is a stretch of three or more overs in which the same two bowlers alternate (A, B, A, B...). Expected runs come from each bowler's own tournament economy. "
           "Caution: a bowler who is being hit is usually taken off, which ends the duo, so duos look tighter than average by construction. Compare duos with each other, not with zero.")

o = B.groupby(["match_id", "innings", "over", "bowler_id", "bowler"], as_index=False).agg(
    balls=("legal_ball", "sum"), runs=("bowler_runs", "sum"), wk=("bowler_wicket", "sum"), dots=("is_dot", "sum"), bteam=("opp", "first"))
econ6 = o.groupby("bowler_id").apply(lambda g: g.runs.sum() / max(g.balls.sum(), 1) * 6)
grp = B.groupby("bowler_id").bowler_group.agg(lambda s: s.mode().iat[0] if s.notna().any() else "Unknown")
ov = o.sort_values(["match_id", "innings", "over", "balls"], ascending=[True, True, True, False]).drop_duplicates(["match_id", "innings", "over"])
ov = ov.sort_values(["match_id", "innings", "over"]).reset_index(drop=True)
ov["exp"] = ov.bowler_id.map(econ6) * ov.balls / 6
mno = dict(zip(M.match_id, M.match_no))

rows, in_duo_idx = [], []
for (m, i), g in ov.groupby(["match_id", "innings"]):
    idx = g.index.to_numpy()
    ids, n, a = g.bowler_id.tolist(), len(g), 0
    while a < n - 2:
        if ids[a] != ids[a + 1] and ids[a] == ids[a + 2]:
            ln = 3
            while a + ln < n and ids[a + ln] == ids[a + (ln % 2)]:
                ln += 1
            s = g.iloc[a:a + ln]
            in_duo_idx.extend(idx[a:a + ln].tolist())
            ga, gb = grp.get(ids[a], "Unknown"), grp.get(ids[a + 1], "Unknown")
            rows.append(dict(match_id=m, innings=i, team=s.bteam.iloc[0], A=s.bowler.iloc[0], B=s.bowler.iloc[1], overs=ln, balls=int(s.balls.sum()),
                             runs=int(s.runs.sum()), wk=int(s.wk.sum()), dots=int(s.dots.sum()), exp=float(s.exp.sum()),
                             combo=" + ".join(sorted([ga, gb])), start=int(s.over.iloc[0])))
            a += ln
        else:
            a += 1
U = pd.DataFrame(rows)
ov["in_duo"] = ov.index.isin(in_duo_idx)
if len(U) < 5:
    st.info("Too few duo spells in the selected stages to analyse.")
    st.stop()
U["rpo"] = U.runs / (U.balls / 6)
U["exp_rpo"] = U.exp / (U.balls / 6)
U["effect"] = U.runs - U.exp
U["label"] = U.A + " + " + U.B + " (" + U.team.map(short) + ", match " + U.match_id.map(mno).astype(str) + ")"

ln = lambda n: n.split()[-1]
avg_len = U.overs.mean()
long_ = U.sort_values(["overs", "rpo"], ascending=[False, True]).iloc[0]
best = U[U.overs >= 4].sort_values("rpo").iloc[0] if (U.overs >= 4).any() else U.sort_values("rpo").iloc[0]
non = ov[~ov.in_duo]
rpo_in = U.runs.sum() / (U.balls.sum() / 6)
rpo_out = non.runs.sum() / max(non.balls.sum() / 6, 1e-9) if len(non) else float("nan")
kpi_row([("🤼", "Duo spells found", len(U)), ("📏", "Average duo length", f"{avg_len:.1f} overs"),
         ("🔗", f"Longest duo ({int(long_.overs)} overs)", f"{ln(long_.A)} + {ln(long_.B)}"), ("💎", f"Tightest duo, 4+ overs ({best.rpo:.2f} an over)", f"{ln(best.A)} + {ln(best.B)}"),
         ("🌀", "Pace + spin share", f"{(U.combo == 'Pace + Spin').mean() * 100:.0f}% of duos")])

takeaways([f"Attacks were run as alternating pairs: the average duo lasted <b>{avg_len:.1f} overs</b> and the longest ran <b>{int(long_.overs)}</b> ({long_.A} and {long_.B} for {short(long_.team)}).",
           f"Overs inside a duo cost <b>{rpo_in:.2f}</b> runs each; the {len(non)} overs outside any duo cost <b>{rpo_out:.2f}</b>. Part of that gap is selection: "
           "a bowler who is hit gets taken off, and that is what ends a duo."])


def c1():
    d = U.sort_values(["overs", "rpo"], ascending=[False, True]).head(10).sort_values("overs")
    fig = px.bar(d, x="overs", y="label", orientation="h", color="team", color_discrete_map=TEAM_COLORS, text=d.apply(lambda r: f"{r.runs}-{r.wk} ({r.rpo:.2f} an over)", axis=1))
    fig.update_layout(title="The ten longest duo spells", xaxis_title="Overs in the duo", yaxis_title="")
    return fig, f"The longest duo was {long_.A} and {long_.B}: {int(long_.overs)} overs for {int(long_.runs)} runs and {int(long_.wk)} wickets."


def c2():
    fig = px.scatter(U, x="exp_rpo", y="rpo", size=U.overs * 3, color="combo", hover_name="label", color_discrete_sequence=["#2673A4", "#DE232D", "#3E9B4F", "#868E96"])
    lo, hi = min(U.exp_rpo.min(), U.rpo.min()) - 0.3, max(U.exp_rpo.max(), U.rpo.max()) + 0.3
    fig.add_trace(go.Scatter(x=[lo, hi], y=[lo, hi], mode="lines", line=dict(color="black", dash="dash"), showlegend=False))
    fig.update_layout(title="Tighter or looser than the two bowlers usually are? (below the line = tighter)", xaxis_title="Runs an over the two usually concede", yaxis_title="Runs an over the pair conceded")
    n_beat = int((U.effect < 0).sum())
    w = U[U.overs >= 4].sort_values("effect")
    extra = f" Best 4+ over pair: {w.iloc[0].A} + {w.iloc[0].B} ({w.iloc[0].effect:+.0f} runs)." if len(w) else ""
    return fig, f"{n_beat} of {len(U)} duos conceded fewer runs than their members usually do ({U.runs.sum() / (U.balls.sum() / 6):.2f} against {U.exp.sum() / (U.balls.sum() / 6):.2f} an over), which is partly selection: bowlers being hit come off.{extra}"


def c3():
    g = U.groupby("combo").agg(duos=("overs", "size"), overs=("overs", "sum"), balls=("balls", "sum"), runs=("runs", "sum"), wk=("wk", "sum"), eff=("effect", "sum")).reset_index()
    g = g[g.overs >= 12]
    if g.empty:
        raise ValueError("too few")
    g["econ"] = g.runs / (g.balls / 6)
    g["wpo"] = g.wk / g.overs
    fig = px.bar(g.sort_values("econ"), x="combo", y="econ", text=g.sort_values("econ").apply(lambda r: f"{r.econ:.2f} | {r.wpo:.2f} wkts/over | {int(r.overs)} ov", axis=1), color_discrete_sequence=["#1D2B5A"])
    fig.update_layout(title="Which pairing of bowler types works best?", xaxis_title="Types at the two ends", yaxis_title="Runs per over")
    b = g.sort_values("econ").iloc[0]
    return fig, f"{b.combo} duos were the tightest ({b.econ:.2f} runs an over over {int(b.overs)} overs); the pairings are compared on overs bowled, with sample sizes in the labels."


def c4():
    p = ov.copy()
    p["nb"], p["nid"], p["nruns"] = p.groupby(["match_id", "innings"]).bowler.shift(-1), p.groupby(["match_id", "innings"]).bowler_id.shift(-1), p.groupby(["match_id", "innings"]).runs.shift(-1)
    p = p.dropna(subset=["nb"])
    p = p[p.bowler_id != p.nid]
    p["pair"] = p.apply(lambda r: " + ".join(sorted([r.bowler, r.nb])), axis=1)
    g = p.groupby("pair").agg(n=("runs", "size"), runs=("runs", "sum"), nruns=("nruns", "sum")).reset_index()
    g["rpo"] = (g.runs + g.nruns) / (g.n * 2)
    g = g.sort_values("n").tail(10)
    fig = px.bar(g, x="n", y="pair", orientation="h", text=g.apply(lambda r: f"{r.rpo:.2f} an over", axis=1), color_discrete_sequence=["#5B2C83"])
    fig.update_layout(title="Pairs that shared the attack most often (back-to-back overs)", xaxis_title="Back-to-back over pairs", yaxis_title="")
    return fig, f"{g.iloc[-1].pair} appeared together most often ({int(g.iloc[-1].n)} back-to-back pairs, {g.iloc[-1].rpo:.2f} runs an over between them)."


def c5():
    d = U.assign(per=U.effect / U.overs)
    r = np.corrcoef(d.overs, d.per)[0, 1] if d.overs.nunique() > 1 else 0
    fig = px.scatter(d, x="overs", y="per", color="team", color_discrete_map=TEAM_COLORS, hover_name="label")
    if d.overs.nunique() > 1:
        b1, b0 = np.polyfit(d.overs, d.per, 1)
        xs = np.array([d.overs.min(), d.overs.max()])
        fig.add_trace(go.Scatter(x=xs, y=b0 + b1 * xs, mode="lines", line=dict(color="black", dash="dash"), showlegend=False))
    fig.add_hline(y=0, line_color="grey")
    fig.update_layout(title="Does keeping the pair on help? Runs saved per over vs length of the duo", xaxis_title="Overs in the duo", yaxis_title="Runs per over above (+) or below (-) expectation")
    return fig, f"Correlation between duo length and runs per over vs expectation: r = {r:.2f} over {len(d)} duos. " + ("Longer duos did not clearly differ." if abs(r) < 0.25 else ("Longer duos were tighter, but a pair that is bowling well is kept on, so length is partly a result, not a cause." if r < 0 else "Longer duos tended to leak more."))


def c6():
    d = U.groupby("team").agg(avg=("overs", "mean"), n=("overs", "size"), longest=("overs", "max")).reset_index().sort_values("avg")
    fig = px.bar(d, x="avg", y="team", orientation="h", color="team", color_discrete_map=TEAM_COLORS, text=d.apply(lambda r: f"{r.avg:.1f} overs on average ({int(r.n)} duos, longest {int(r.longest)})", axis=1))
    fig.update_layout(title="How settled was each attack? Average length of a duo spell", xaxis_title="Overs per duo", yaxis_title="", showlegend=False)
    return fig, f"{d.iloc[-1].team} kept its pairs together longest ({d.iloc[-1].avg:.1f} overs per duo); {d.iloc[0].team} rotated fastest ({d.iloc[0].avg:.1f})."


block("1. The longest duo spells", c1, height=420)
l, r = st.columns(2)
with l:
    block("2. Beating the sum of the parts", c2, height=420)
with r:
    block("3. Pace and spin pairings", c3, height=420)
l, r = st.columns(2)
with l:
    block("4. The most frequent partners", c4, height=420)
with r:
    block("5. Does a longer duo help?", c5, height=420)
block("6. How settled was each attack?", c6, height=420)
