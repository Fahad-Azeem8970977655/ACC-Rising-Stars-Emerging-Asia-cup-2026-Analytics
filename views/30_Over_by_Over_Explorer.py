import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, PHASE_COLORS, raw_sheet

D = page_setup("Over-by-Over Explorer", "📶", "Every over of every innings: who bowled it, what it cost and where the wickets fell")
M, I = D["matches"], D["innings"]
ids = set(M.match_id)
MH = raw_sheet("ACC_Manhattan").drop_duplicates()          # the workbook lists every over twice; keep one copy
MW = raw_sheet("ACC_ManhattanWickets").drop_duplicates()
MH = MH[MH.match_id.isin(ids)].merge(I[["match_id", "innings", "team"]], on=["match_id", "innings"], how="left").merge(M[["match_id", "match_no", "label"]], on="match_id", how="left")
MW = MW[MW.match_id.isin(ids)].merge(I[["match_id", "innings", "team"]], on=["match_id", "innings"], how="left")
if MH.empty:
    st.info("No over-by-over data for the selected stages.")
    st.stop()
MH["over"] = MH.over_no + 1
MW["over"] = MW.over_no + 1

Ms = M.sort_values("match_no")
labels = (Ms.match_no.astype(str) + ". " + Ms.label).tolist()
sel = st.sidebar.selectbox("Match (charts 1)", labels, index=len(labels) - 1)
mid = Ms.iloc[labels.index(sel)].match_id
bowlers = MH.groupby("bowler").size().sort_values(ascending=False).index.tolist()
bsel = st.sidebar.selectbox("Bowler (charts 3 and 7)", bowlers)

worst = MH.sort_values("over_runs", ascending=False).iloc[0]
mai = int((MH.bowler_runs == 0).sum())
kpi_row([("🔢", "Overs recorded", f"{MH.groupby(['match_id', 'innings', 'over_no']).ngroups:,}"), ("⚡", "Runs per over", f"{MH.over_runs.mean():.2f}"),
         ("0️⃣", "Scoreless overs", mai, "Overs where the bowler conceded no runs"),
         ("💣", "Overs costing 15+", int((MH.over_runs >= 15).sum())), ("☝️", "Overs with a wicket", int((MH.wickets > 0).sum())),
         ("🔥", "Dearest over", f"{int(worst.over_runs)} ({worst.bowler})")])

takeaways([f"The most expensive over of the event cost <b>{int(worst.over_runs)}</b> runs: <b>{worst.bowler}</b> was hit for it in over {int(worst.over)} by {short(worst.team)} ({worst.label}).",
           f"{mai} overs conceded no runs; {int((MH.over_runs >= 15).sum())} cost 15 or more. Overs with a wicket averaged {MH[MH.wickets > 0].over_runs.mean():.1f} runs, overs without one {MH[MH.wickets == 0].over_runs.mean():.1f}."])


def c1():
    d = MH[MH.match_id == mid].copy()
    d["lab"] = np.where(d.wickets > 0, d.wickets.astype(int).map(lambda n: "W" * n), "")
    d["t"] = d.team.map(short)
    fig = px.bar(d, x="over", y="over_runs", color="bowler", text="lab", facet_col="t")
    fig.update_traces(textposition="outside")
    fig.update_layout(title="Manhattan chart of the chosen match (W = wicket in the over, colour = bowler)", xaxis_title="Over", yaxis_title="Runs in the over")
    b = d.sort_values("over_runs").iloc[-1]
    return fig, f"Biggest over of the match: {int(b.over_runs)} runs by {b.bowler} (over {int(b.over)}). {int((d.wickets > 0).sum())} overs had a wicket."


def c2():
    d = MH.copy()
    d["row"] = d.match_no.astype(str) + ". " + d.team.map(short) + " (inns " + d.innings.astype(str) + ")"
    pv = d.pivot_table(index="row", columns="over", values="over_runs", aggfunc="sum").sort_index()
    fig = go.Figure(go.Heatmap(z=pv.values, x=pv.columns, y=pv.index, colorscale="YlOrRd", colorbar=dict(title="Runs")))
    fig.update_layout(title="Runs in every over of every innings", xaxis_title="Over", yaxis_title="", yaxis_autorange="reversed")
    col = pv.mean().sort_values()
    return fig, f"Over {int(col.index[-1])} was the dearest on average ({col.iloc[-1]:.1f} runs), over {int(col.index[0])} the cheapest ({col.iloc[0]:.1f})."


def c3():
    d = MH[MH.bowler == bsel]
    fig = px.scatter(d, x="over", y="bowler_runs", color="label", size=d.wickets * 7 + 9, hover_data=["wickets"])
    fig.update_layout(title=f"{bsel}: every over he bowled (bubble grows with wickets)", xaxis_title="Over of the innings", yaxis_title="Runs conceded")
    w = int(d.wickets.sum())
    return fig, (f"{bsel} bowled {len(d)} overs: {int(d.bowler_runs.sum())} runs ({d.bowler_runs.mean():.2f} an over), {w} wickets. "
                 f"Best over {int(d.bowler_runs.min())}, worst {int(d.bowler_runs.max())}.")


def c4():
    d = MH.sort_values("over_runs", ascending=False).head(12).copy()
    d["lab"] = d.bowler + " | " + d.team.map(short) + " inns, over " + d.over.astype(str)
    d = d.sort_values("over_runs")
    fig = px.bar(d, x="over_runs", y="lab", orientation="h", text=d.over_runs.astype(int), color_discrete_sequence=["#DE232D"])
    fig.update_layout(title="The 12 most expensive overs", xaxis_title="Runs", yaxis_title="")
    return fig, f"{d.iloc[-1].bowler} suffered the dearest over ({int(d.iloc[-1].over_runs)}); {int((d.over_runs >= 20).sum())} of the top 12 cost 20 or more."


def c5():
    g = MW.groupby("over").size().reindex(range(1, 51), fill_value=0).reset_index(name="n")
    g["phase"] = np.where(g.over <= 10, "Powerplay", np.where(g.over <= 40, "Middle", "Death"))
    fig = px.bar(g, x="over", y="n", color="phase", color_discrete_map=PHASE_COLORS)
    fig.update_layout(title="Wickets by over number (all innings)", xaxis_title="Over", yaxis_title="Wickets")
    p = g.sort_values("n").iloc[-1]
    return fig, f"Most wickets fell in over {int(p.over)} ({int(p.n)}). Powerplay {int(g[g.phase == 'Powerplay'].n.sum())}, middle {int(g[g.phase == 'Middle'].n.sum())}, death {int(g[g.phase == 'Death'].n.sum())}."


def c6():
    d = MH[MH.bowler_runs == 0].groupby("bowler").size().sort_values().tail(8)
    if d.empty:
        raise ValueError("no maidens")
    fig = px.bar(x=d.values, y=d.index, orientation="h", color_discrete_sequence=["#3E9B4F"])
    fig.update_layout(title="Most overs with no runs conceded", xaxis_title="Overs", yaxis_title="")
    return fig, f"{d.index[-1]} bowled {int(d.iloc[-1])} scoreless overs, the most in the event."


def c7():
    a = MH[MH.bowler == bsel].assign(g=bsel)
    b = MH[MH.bowler != bsel].assign(g="Everyone else")
    fig = px.histogram(pd.concat([a, b]), x="bowler_runs", color="g", histnorm="percent", barmode="overlay", nbins=20, opacity=0.65,
                       color_discrete_sequence=["#DE232D", "#1D2B5A"])
    fig.update_layout(title=f"How many runs {bsel}'s overs cost, vs everyone else", xaxis_title="Runs in the over", yaxis_title="% of overs")
    return fig, f"{(a.bowler_runs <= 3).mean() * 100:.0f}% of {bsel}'s overs cost 3 or fewer runs, against {(b.bowler_runs <= 3).mean() * 100:.0f}% for everyone else."


block("1. Manhattan chart of one match", c1, height=420)
block("2. Heatmap: every over of every innings", c2, height=720)
l, r = st.columns(2)
with l:
    block("3. One bowler's overs", c3, height=400)
with r:
    block("4. The most expensive overs", c4, height=400)
l, r = st.columns(2)
with l:
    block("5. Where wickets fall", c5, height=380)
with r:
    block("6. Scoreless overs", c6, height=380)
block("7. How a bowler's overs are spread", c7, height=380)
