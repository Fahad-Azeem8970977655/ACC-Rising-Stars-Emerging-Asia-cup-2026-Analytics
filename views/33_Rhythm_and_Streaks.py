import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS

D = page_setup("Rhythm & Streaks", "🎼", "Does the sixth ball differ from the first? Do boundaries come in streaks? Do bowlers bounce back?")
B = D["balls"]
st.caption("Every claim here is tested against chance: when a pattern is within what luck alone would produce, the text says so. "
           "All counts use legal deliveries; wides and no-balls are left out.")

L = B[B.legal_ball == 1].copy().reset_index(drop=True)
L["pos"] = L.groupby(["match_id", "innings", "over"]).cumcount() + 1
L = L[L.pos <= 6].reset_index(drop=True)
L["wk"] = L.is_wicket == 1
L["cls"] = np.select([L.wk, L.is_six == 1, L.is_four == 1, L.total_runs == 0], ["Wicket", "Six", "Four", "Dot"], "1-3 runs")
L["bd"] = L.cls.isin(["Four", "Six"])
L["prev"] = L.groupby(["match_id", "innings"]).cls.shift(1)
chain = np.zeros(len(L), dtype=int)
for _, idx in L.groupby(["match_id", "innings"]).indices.items():
    c = 0
    for i in idx:
        chain[i] = c
        c = c + 1 if L.cls.iat[i] == "Dot" else 0
L["chain"] = chain

base_bd = L.bd.mean() * 100
# what each ball "should" produce given WHO is batting and WHICH phase it is: hitters and the death overs boundary more often anyway
rb = L.groupby("batter_id").bd.agg(["mean", "size"])
rbp = L.groupby(["batter_id", "phase"]).bd.agg(["mean", "size"])
rp = L.groupby("phase").bd.mean()
m_bp, n_bp = rbp["mean"].to_dict(), rbp["size"].to_dict()
L["p_ctx"] = [m_bp[(b_, ph)] if n_bp[(b_, ph)] >= 30 else (rb.at[b_, "mean"] if rb.at[b_, "size"] >= 30 else rp[ph]) for b_, ph in zip(L.batter_id, L.phase)]
after = L[L.prev.isin(["Four", "Six"])]
obs_a, exp_a = int(after.bd.sum()), float(after.p_ctx.sum())
z_raw = (after.bd.mean() - L.bd.mean()) / np.sqrt(L.bd.mean() * (1 - L.bd.mean()) / max(len(after), 1))
z = (obs_a - exp_a) / np.sqrt((after.p_ctx * (1 - after.p_ctx)).sum())
verdict = "a real lift" if z > 1.96 else ("a real dip" if z < -1.96 else "within normal chance")
exp_rate = exp_a / len(after) * 100

kpi_row([("🎯", "Legal deliveries", f"{len(L):,}"), ("💥", "Boundary rate", f"{base_bd:.1f}%"),
         ("🔁", "Boundary right after a boundary", f"{after.bd.mean() * 100:.1f}% (n={len(after)})"),
         ("🧪", "Hot hand, after allowing for batter and phase", verdict), ("🔟", "Dot rate", f"{(L.cls == 'Dot').mean() * 100:.1f}%")])

takeaways([f"After a boundary the next ball is a boundary <b>{after.bd.mean() * 100:.1f}%</b> of the time, against {base_bd:.1f}% overall. "
           f"But the batters who just hit a boundary are the big hitters, and often it is the death overs: allowing for who is batting and the phase, "
           f"the expected rate is <b>{exp_rate:.1f}%</b>. Verdict: <b>{verdict}</b> (z = {z:+.1f}; the raw, unadjusted gap alone would give z = {z_raw:+.1f}).",
           "Every test on this page is made against what chance would produce given the batter and the phase, so a streak only counts if it goes beyond that."])


def c1():
    g = L.groupby("pos").agg(rpb=("total_runs", "mean"), n=("pos", "size"), wk=("wk", "mean")).reset_index()
    fig = px.bar(g, x="pos", y="rpb", text=g.apply(lambda r: f"{r.rpb:.2f}", axis=1), color_discrete_sequence=["#2673A4"])
    fig.add_hline(y=L.total_runs.mean(), line_dash="dash", annotation_text="average", annotation_position="top left")
    fig.update_layout(title="Runs per ball, by ball of the over", xaxis_title="Ball of the over", yaxis_title="Runs per ball", xaxis=dict(dtick=1))
    t = g.sort_values("rpb")
    return fig, (f"Ball {int(t.iloc[-1].pos)} of the over was the most productive ({t.iloc[-1].rpb:.2f} runs), ball {int(t.iloc[0].pos)} the least ({t.iloc[0].rpb:.2f}); "
                 f"{int(g.n.min())}+ deliveries sit behind each bar, so a gap under about 0.08 runs is noise.")


def c2():
    g = L.groupby("pos").agg(dotp=("cls", lambda s: (s == "Dot").mean() * 100), bd=("bd", lambda s: s.mean() * 100), wk=("wk", lambda s: s.mean() * 100)).reset_index()
    fig = go.Figure()
    for col, name, colr in [("dotp", "Dot balls %", "#868E96"), ("bd", "Boundaries %", "#DE232D"), ("wk", "Wickets %", "#1D2B5A")]:
        fig.add_trace(go.Scatter(x=g.pos, y=g[col], mode="lines+markers", name=name, line=dict(color=colr, width=3)))
    fig.update_layout(title="Dots, boundaries and wickets by ball of the over", xaxis_title="Ball of the over", yaxis_title="% of balls", xaxis=dict(dtick=1))
    return fig, (f"Dot balls range from {g.dotp.min():.0f}% to {g.dotp.max():.0f}% across the six positions; boundaries from {g.bd.min():.1f}% to {g.bd.max():.1f}%; "
                 f"wickets from {g.wk.min():.1f}% to {g.wk.max():.1f}%.")


def c3():
    order = ["Dot", "1-3 runs", "Four", "Six", "Wicket"]
    d = L.dropna(subset=["prev"])
    g = d.groupby(["prev", "cls"]).size().reset_index(name="n")
    fig = px.bar(g, x="prev", y="n", color="cls", barnorm="percent", category_orders={"prev": order, "cls": order},
                 color_discrete_map={"Dot": "#868E96", "1-3 runs": "#2673A4", "Four": "#F78225", "Six": "#DE232D", "Wicket": "#1D2B5A"})
    fig.update_layout(title="What happens next: the following ball, by how the previous ball went", xaxis_title="Previous ball", yaxis_title="Share of next balls (%)")
    aw = d[d.prev == "Wicket"]
    return fig, (f"After a boundary: {after.bd.mean() * 100:.1f}% boundaries (about {exp_rate:.1f}% expected for those batters in those phases), {(after.cls == 'Dot').mean() * 100:.0f}% dots, "
                 f"{after.wk.mean() * 100:.1f}% wickets (n={len(after)}). After a wicket: {(aw.cls == 'Dot').mean() * 100:.0f}% dots (n={len(aw)}).")


def c4():
    seg = L.groupby(["match_id", "innings"]).ngroup().values
    cut = np.flatnonzero(np.diff(seg)) + 1

    def streaks(flag):
        arr = np.insert(flag.astype(int), cut, 0)                       # a gap between innings so streaks never join across them
        d = np.diff(np.r_[0, arr, 0])
        ln = np.flatnonzero(d == -1) - np.flatnonzero(d == 1)
        return pd.Series(np.clip(ln, 1, 4)).value_counts().reindex([1, 2, 3, 4], fill_value=0)
    obs = streaks(L.bd.values)
    rng = np.random.default_rng(7)
    sims = np.mean([streaks(rng.random(len(L)) < L.p_ctx.values).values for _ in range(300)], axis=0)
    labels = ["1 boundary", "2 in a row", "3 in a row", "4+ in a row"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=labels, y=obs.values, name="Observed", marker_color="#DE232D"))
    fig.add_trace(go.Bar(x=labels, y=sims, name="Expected for these batters and phases", marker_color="#1D2B5A"))
    fig.update_layout(barmode="group", title="Boundary streaks: seen vs what these batters and phases would produce by chance", xaxis_title="Length of the streak", yaxis_title="Number of streaks")
    o2, e2 = int(obs.loc[[2, 3, 4]].sum()), float(sims[1:].sum())
    return fig, (f"Streaks of two or more boundaries: {o2} seen against {e2:.0f} expected from chance (simulated 300 times, using each batter's own boundary rate in each phase). "
                 + ("More streaks than chance predicts." if o2 > e2 * 1.2 else "Fewer streaks than chance predicts." if o2 < e2 * 0.8 else "Streaks are about as common as chance predicts."))


def c5():
    g = L.assign(ch=L.chain.clip(upper=6)).groupby("ch").agg(n=("ch", "size"), bd=("bd", lambda s: s.mean() * 100), wk=("wk", lambda s: s.mean() * 100),
                                                            sc=("total_runs", lambda s: (s > 0).mean() * 100)).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=g.ch, y=g.sc, mode="lines+markers", name="Scoring ball %", line=dict(color="#2673A4", width=3)))
    fig.add_trace(go.Scatter(x=g.ch, y=g.bd, mode="lines+markers", name="Boundary %", line=dict(color="#DE232D", width=3)))
    fig.add_trace(go.Scatter(x=g.ch, y=g.wk, mode="lines+markers", name="Wicket %", line=dict(color="#1D2B5A", width=3)))
    fig.update_layout(title="The release valve: what comes after a run of dot balls", xaxis_title="Dot balls in a row before this ball (6 = six or more)", yaxis_title="% of balls", xaxis=dict(dtick=1))
    a, z_ = g.iloc[0], g.iloc[-1]
    return fig, (f"With no dots before it a ball produced a boundary {a.bd:.1f}% of the time; after 6+ dots in a row, {z_.bd:.1f}% (n={int(z_.n)}). "
                 f"The chance of a wicket moved from {a.wk:.1f}% to {z_.wk:.1f}%.")


def c6():
    o = B.groupby(["match_id", "innings", "over"]).total_runs.sum().reset_index().sort_values(["match_id", "innings", "over"])
    o["res1"] = o.total_runs - o.over.map(o.groupby("over").total_runs.mean())                     # remove the usual score for that over number
    o["res"] = o.res1 - o.groupby(["match_id", "innings"]).res1.transform("mean")                   # and each innings' own scoring level
    for c in ("total_runs", "res1", "res"):
        o["n_" + c] = o.groupby(["match_id", "innings"])[c].shift(-1)
    o = o.dropna(subset=["n_res"])
    o = o[(o.over > 1) & (o.over < 50)]
    r_raw, r1, r2_ = (np.corrcoef(o.total_runs, o.n_total_runs)[0, 1], np.corrcoef(o.res1, o.n_res1)[0, 1], np.corrcoef(o.res, o.n_res)[0, 1])
    b1, b0 = np.polyfit(o.res, o.n_res, 1)
    fig = px.scatter(o, x="res", y="n_res", opacity=0.35, color_discrete_sequence=["#2673A4"])
    xs = np.array([o.res.min(), o.res.max()])
    fig.add_trace(go.Scatter(x=xs, y=b0 + b1 * xs, mode="lines", name="Trend", line=dict(color="#DE232D", width=3)))
    fig.update_layout(title="Does a big over carry on? (after removing the over-number and innings scoring levels)", xaxis_title="Runs above this innings' usual for this over", yaxis_title="Same measure, next over", showlegend=False)
    se = 1 / np.sqrt(len(o))
    return fig, (f"Raw correlation between an over and the next: r = {r_raw:.2f}. Removing the usual score for each over number: {r1:.2f}. Also removing each innings' own scoring level "
                 f"(a flat pitch or strong batters lift every over): r = {r2_:.2f} over {len(o):,} pairs, a slope of {b1:+.2f} runs per run. "
                 + ("That is within chance: apart from the innings' overall level, overs carry no momentum." if abs(r2_) < 2 * se else "A statistically detectable but tiny carry-over remains: practically negligible." if abs(r2_) < 0.15 else "A small genuine carry-over remains." if abs(r2_) < 0.25 else "Overs carry real momentum."))


def c7():
    o = B.groupby(["match_id", "innings", "over", "bowler_id", "bowler"], as_index=False).agg(balls=("legal_ball", "sum"), runs=("bowler_runs", "sum"))
    o = o[o.balls >= 6].sort_values(["match_id", "innings", "bowler_id", "over"])
    o["next"] = o.groupby(["match_id", "innings", "bowler_id"]).runs.shift(-1)
    base = o.groupby("bowler_id").runs.mean()
    o["excess"] = o.next - o.bowler_id.map(base)
    o = o.dropna(subset=["next"])
    o["band"] = pd.cut(o.runs, [-1, 4, 8, 11, 100], labels=["Tidy (0-4)", "Normal (5-8)", "Expensive (9-11)", "Hit hard (12+)"])
    g = o.groupby("band", observed=True).agg(ex=("excess", "mean"), n=("excess", "size"), sd=("excess", "std")).reset_index()
    fig = px.bar(g, x="band", y="ex", text=g.apply(lambda r: f"{r.ex:+.2f} (n={int(r.n)})", axis=1), color_discrete_sequence=["#5B2C83"])
    fig.add_hline(y=0, line_color="black")
    fig.update_layout(title="Bounce-back: next over by the same bowler, against his own average", xaxis_title="How the previous over went", yaxis_title="Runs above (+) or below (-) his average")
    h = g[g.band == "Hit hard (12+)"]
    if len(h):
        zz = h.ex.iloc[0] / (h.sd.iloc[0] / np.sqrt(h.n.iloc[0]))
        msg = (f"After an over costing 12+, the same bowler's next over cost {h.ex.iloc[0]:+.2f} runs against his own average (n={int(h.n.iloc[0])}, z = {zz:+.1f}): "
               + ("they were hit again more than usual." if zz > 1.96 else "they did bounce back." if zz < -1.96 else "no clear bounce-back or collapse beyond chance."))
    else:
        msg = ""
    return fig, msg + " Only bowlers who were given another over are counted."


block("1. Ball-of-the-over rhythm", c1, height=380)
l, r = st.columns(2)
with l:
    block("2. Dots, boundaries and wickets by ball", c2, height=380)
with r:
    block("3. What follows each outcome", c3, height=380)
l, r = st.columns(2)
with l:
    block("4. Do boundaries come in streaks?", c4, height=380)
with r:
    block("5. The release valve after dot balls", c5, height=380)
l, r = st.columns(2)
with l:
    block("6. Does a big over carry on?", c6, height=380)
with r:
    block("7. Do bowlers bounce back?", c7, height=380)
