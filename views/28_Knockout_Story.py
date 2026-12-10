import re
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, load_data
from utils.winprob import fit_model, chase_curve

D = page_setup("Knockout Story", "🏆", "The semi-finals and the final, and how the four teams got there")
st.caption("This page always covers the whole event (it ignores the stage filter) because the knockouts only make sense next to the group stage.")
F = load_data()
M, B, I, BT, BW, STD = F["matches"], F["balls"], F["innings"], F["batting"], F["bowling"], F["standings"]
K = M[M.knockout].sort_values("match_no")
if K.empty:
    st.info("This workbook has no knockout matches yet.")
    st.stop()

labels = (K.match_no.astype(str) + ". " + K.label).tolist()
sel = st.sidebar.selectbox("Knockout match (charts 3-5)", labels, index=len(labels) - 1)
row = K.iloc[labels.index(sel)]
mid = row.match_id

model = fit_model(B)
C = chase_curve(B, M, model)
fin = K[K.stage == "Final"]
champ = fin.iloc[0].winner if len(fin) else None
G = M[~M.knockout]
ko_avg, gr_avg = K.total_runs.mean(), G.total_runs.mean()
tight = K.sort_values("cushion").iloc[0]
ko_teams = sorted(set(K.team1) | set(K.team2))

kpi_row([("🏆", "Champion", champ or "not decided"),
         ("📋", "Final result", re.sub(r"\s*\(.*?\)", "", fin.iloc[0].result) if len(fin) else "n/a"),
         ("⭐", "Final: player of the match", fin.iloc[0].pom if len(fin) else "n/a"),
         ("🔥", "Runs per match", f"{ko_avg:.0f} knockout vs {gr_avg:.0f} group"),
         ("🔁", "Knockouts won chasing", f"{int(K.chase_win.sum())} of {len(K)}"),
         ("😮‍💨", "Closest knockout", f"{tight.label}")])

tk = []
if len(fin):
    f0 = fin.iloc[0]
    fi = I[I.match_id == f0.match_id]
    ch = fi[fi.innings == 2].iloc[0]
    if f0.chase_win:
        tk.append(f"<b>{f0.winner}</b> won the final chasing <b>{int(f0.target)}</b>: they finished on {int(ch.runs)}/{int(ch.wkts)} with "
                  f"<b>{300 - int(ch.balls)} balls to spare</b> but only <b>{10 - int(ch.wkts)} {'wicket' if 10 - int(ch.wkts) == 1 else 'wickets'} in hand</b>.")
    else:
        tk.append(f"<b>{f0.winner}</b> won the final by defending {int(f0.target) - 1}: {f0.result.replace('  ', ' ')}.")
tk.append(f"Knockout matches averaged <b>{ko_avg:.0f}</b> runs against <b>{gr_avg:.0f}</b> in the group stage.")
tk.append("Semi-finals: " + "; ".join(f"{r.winner} beat {r.loser}" for r in K[K.stage == "Semi-Final"].itertuples()) + ".")
takeaways(tk)


def c1():
    I2 = I.merge(I[["match_id", "team", "runs", "balls"]].rename(columns={"team": "opp", "runs": "o_runs", "balls": "o_balls"}), on=["match_id", "opp"])
    I2 = I2[I2.team.isin(ko_teams)].copy()
    I2["phase"] = np.where(I2.stage.str.startswith("Group"), "Group stage", "Knockouts")
    g = I2.groupby(["team", "phase"]).agg(r=("runs", "sum"), b=("balls", "sum"), o=("o_runs", "sum"), ob=("o_balls", "sum")).reset_index()
    g["net"] = g.r / g.b * 6 - g.o / g.ob * 6
    g["t"] = g.team.map(short)
    fig = px.bar(g, x="t", y="net", color="phase", barmode="group", color_discrete_map={"Group stage": "#2673A4", "Knockouts": "#DE232D"})
    fig.update_layout(title="Run-rate edge (scored minus conceded, per over): group stage vs knockouts", xaxis_title="", yaxis_title="Runs per over")
    p = g.pivot(index="team", columns="phase", values="net").dropna()
    d = (p["Knockouts"] - p["Group stage"]).sort_values()
    lead = f"{d.index[-1]} improved most in the knockouts ({d.iloc[-1]:+.2f} runs per over)" if d.iloc[-1] > 0 else f"{d.index[-1]} slipped least in the knockouts ({d.iloc[-1]:+.2f} runs per over)"
    return fig, (f"{lead}; {d.index[0]} fell most ({d.iloc[0]:+.2f}). " + ("Every team did worse against knockout opposition than in the group stage. " if (d < 0).all() else "")
                 + "Knockout samples are only 1-2 matches per team.")


def c2():
    g = M.groupby("stage").agg(avg=("total_runs", "mean"), n=("match_id", "size")).reindex(["Group A", "Group B", "Semi-Final", "Final"]).dropna().reset_index()
    fig = px.bar(g, x="stage", y="avg", text=g.apply(lambda r: f"{r.avg:.0f} ({int(r.n)} matches)", axis=1), color_discrete_sequence=["#1D2B5A"])
    fig.update_layout(title="Average runs per match by stage", xaxis_title="", yaxis_title="Runs per match")
    return fig, f"The final produced {M[M.stage == 'Final'].total_runs.iloc[0]:.0f} runs, the semi-finals averaged {g[g.stage == 'Semi-Final'].avg.iloc[0]:.0f}." if len(fin) else "No final yet."


def c3():
    b = B[B.match_id == mid]
    fig = go.Figure()
    for inn, g in b.groupby("innings"):
        g = g.sort_values(["over_ball", "team_score"], kind="stable")
        t = g.team.iloc[0]
        fig.add_trace(go.Scatter(x=g.legal_idx / 6, y=g.team_score, mode="lines", name=short(t), line=dict(color=TEAM_COLORS.get(t, "#555"), width=3)))
    fig.update_layout(title=f"Worm chart: {row.label}", xaxis_title="Overs", yaxis_title="Runs")
    i = I[I.match_id == mid].sort_values("innings")
    return fig, f"{i.iloc[0].team} {int(i.iloc[0].runs)}/{int(i.iloc[0].wkts)}, {i.iloc[1].team} {int(i.iloc[1].runs)}/{int(i.iloc[1].wkts)}. {row.result.replace('  ', ' ')}."


def c4():
    c = C[C.match_id == mid].copy()
    c["over_f"] = c.legal_idx / 6
    fig = go.Figure(go.Scatter(x=c.over_f, y=c.p * 100, mode="lines", line=dict(color="#DE232D", width=3), name="Chasing side win chance"))
    fig.add_hline(y=50, line_dash="dash")
    fig.update_layout(title=f"Win chance of the chasing side ({row.second_bat}): {row.label}", xaxis_title="Overs", yaxis_title="Win chance %", yaxis_range=[0, 100])
    big = c.loc[c.dp.abs().idxmax()]
    return fig, (f"Started at {c.p_before.iloc[0] * 100:.0f}%; biggest swing at over {big.over_ball} ({big.dp * 100:+.0f} points, {big.batter} v {big.bowler}). "
                 f"The chase {'succeeded' if row.chase_win else 'failed'}.")


def c5():
    g = B[B.match_id == mid].groupby(["innings", "team", "over"]).total_runs.sum().reset_index()
    g["t"] = g.team.map(short)
    fig = px.bar(g, x="over", y="total_runs", color="t", barmode="group", color_discrete_map={short(t): c for t, c in TEAM_COLORS.items()})
    fig.update_layout(title=f"Runs in every over: {row.label}", xaxis_title="Over", yaxis_title="Runs")
    b = g.sort_values("total_runs").iloc[-1]
    return fig, f"Biggest over: {int(b.total_runs)} runs ({b.t}, over {int(b.over)})."


def c6():
    d = BT[BT.match_id.isin(K.match_id)].groupby(["name", "team"]).agg(runs=("runs", "sum"), balls=("balls", "sum")).reset_index().sort_values("runs").tail(8)
    fig = px.bar(d, x="runs", y="name", color="team", color_discrete_map=TEAM_COLORS, orientation="h", text=d.apply(lambda r: f"{int(r.runs)} off {int(r.balls)}", axis=1))
    fig.update_layout(title="Top run-scorers in the knockouts", xaxis_title="Runs", yaxis_title="")
    return fig, f"{d.iloc[-1]['name']} scored the most in the knockouts: {int(d.iloc[-1].runs)} off {int(d.iloc[-1].balls)} balls."


def c7():
    d = BW[BW.match_id.isin(K.match_id)].groupby(["name", "team"]).agg(w=("wickets", "sum"), r=("runs", "sum"), b=("legal_balls", "sum")).reset_index()
    d["econ"] = d.r / (d.b / 6)
    d = d.sort_values(["w", "econ"], ascending=[True, False]).tail(8)
    fig = px.bar(d, x="w", y="name", color="team", color_discrete_map=TEAM_COLORS, orientation="h", text=d.apply(lambda r: f"{int(r.w)} (econ {r.econ:.2f})", axis=1))
    fig.update_layout(title="Top wicket-takers in the knockouts", xaxis_title="Wickets", yaxis_title="")
    return fig, f"{d.iloc[-1]['name']} took {int(d.iloc[-1].w)} knockout wickets at an economy of {d.iloc[-1].econ:.2f}."


def c8():
    rows = []
    for t in ko_teams:
        s = STD[STD.team == t].iloc[0]
        km = K[(K.team1 == t) | (K.team2 == t)]
        def res(stage):
            r = km[km.stage == stage]
            if r.empty:
                return "-"
            r = r.iloc[0]
            opp = r.team2 if r.team1 == t else r.team1
            return f"{'Won' if r.winner == t else 'Lost'} v {short(opp)}"
        rows.append((t, s.group, int(s.points), f"{s.nrr:+.2f}", res("Semi-Final"), res("Final")))
    rows.sort(key=lambda x: (x[5] == "-", x[5].startswith("Lost")))
    c = list(zip(*rows))
    fig = go.Figure(go.Table(header=dict(values=["Team", "Group", "Group points", "Group NRR", "Semi-final", "Final"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             cells=dict(values=c, align="left", height=28)))
    fig.update_layout(title="The road to the final")
    rk = STD.sort_values(["group", "points", "nrr"], ascending=[True, False, False]).copy()
    rk["rank"] = rk.groupby("group").cumcount() + 1
    top2 = rk[rk.team.isin(ko_teams)]["rank"] <= 2
    return fig, ("Every semi-finalist finished in the top two of its group." if top2.all() else f"{int((~top2).sum())} semi-finalist(s) came from outside the top two of their group.")


l, r = st.columns(2)
with l:
    block("1. Group form vs knockout form", c1, height=400)
with r:
    block("2. Scoring by stage", c2, height=400)
l, r = st.columns(2)
with l:
    block("3. Worm chart (match chosen in the sidebar)", c3, height=400)
with r:
    block("4. Win chance of the chase", c4, height=400)
block("5. Over by over in the chosen match", c5, height=380)
l, r = st.columns(2)
with l:
    block("6. Knockout run-scorers", c6, height=400)
with r:
    block("7. Knockout wicket-takers", c7, height=400)
block("8. The road to the final", c8, height=300)
