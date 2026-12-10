import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, raw_sheet

D = page_setup("Head-to-Head Matrix", "🥊", "Pick a batter and a bowler and see every ball between them, plus the tournament-wide matrix")
M, PL, B = D["matches"], D["players"], D["balls"]
H = B.groupby(["match_id", "batter_id", "bowler_id", "batter", "bowler"]).agg(
    runs=("batter_runs", "sum"), balls=("ball_faced", "sum"), dots=("bat_dot", "sum"), fours=("is_four", "sum"), sixes=("is_six", "sum"),
    dismissals=("bowler_wicket", "sum")).reset_index()
H = H[H.balls > 0]
if H.empty:
    st.info("No head-to-head data for the selected stages.")
    st.stop()
st.caption("Built from the ball-by-ball table, so runs are runs off the bat and balls are balls faced (wides do not count). "
           "ACC's own head-to-head sheet counts wides and byes as runs, which is why its totals are a little higher. Run-outs are not credited to the bowler.")
tm = dict(zip(PL.player_id, PL.team_name))
H["bteam"], H["wteam"] = H.batter_id.map(tm), H.bowler_id.map(tm)
P = H.groupby(["batter_id", "bowler_id", "batter", "bowler", "bteam", "wteam"]).agg(
    runs=("runs", "sum"), balls=("balls", "sum"), dots=("dots", "sum"), fours=("fours", "sum"), sixes=("sixes", "sum"),
    dis=("dismissals", "sum"), matches=("match_id", "nunique")).reset_index()
P["sr"] = P.runs / P.balls.replace(0, np.nan) * 100
P["dot_pct"] = P.dots / P.balls.replace(0, np.nan) * 100
P["label"] = P.batter + " v " + P.bowler

batters = P.groupby("batter").balls.sum().sort_values(ascending=False).index.tolist()
bat = st.sidebar.selectbox("Batter", batters)
vs = P[P.batter == bat].sort_values("balls", ascending=False)
bowl = st.sidebar.selectbox("Bowler", vs.bowler.tolist())
pair = P[(P.batter == bat) & (P.bowler == bowl)].iloc[0]
bw_all = P[P.bowler == bowl]

kpi_row([("🔗", "Batter-bowler pairs", f"{len(P):,}"), ("🥊", "Balls in the chosen duel", int(pair.balls)),
         ("🏏", "Runs in the duel", f"{int(pair.runs)} (SR {pair.sr:.0f})"), ("☝️", "Dismissals in the duel", int(pair.dis)),
         ("⚫", "Dot-ball %", f"{pair.dot_pct:.0f}%"), ("🔁", "Matches they met in", int(pair.matches))])

mx = P[P.balls >= 12].sort_values("sr")
takeaways([f"<b>{bat}</b> faced <b>{bowl}</b> for {int(pair.balls)} balls and scored {int(pair.runs)} (strike rate {pair.sr:.0f}); he was dismissed {int(pair.dis)} time(s).",
           (f"Across the whole event, the toughest duel (12+ balls) was <b>{mx.iloc[0].batter}</b> against <b>{mx.iloc[0].bowler}</b> (SR {mx.iloc[0].sr:.0f}); "
            f"the one-sided best for a batter was <b>{mx.iloc[-1].batter}</b> against <b>{mx.iloc[-1].bowler}</b> (SR {mx.iloc[-1].sr:.0f}).") if len(mx) else None])


def c1():
    d = H[(H.batter == bat) & (H.bowler == bowl)].merge(M[["match_id", "match_no", "label"]], on="match_id").sort_values("match_no")
    if d.empty:
        raise ValueError("they did not meet")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d.match_no.astype(str) + ". " + d.label, y=d.balls, name="Balls", marker_color="#1D2B5A"))
    fig.add_trace(go.Bar(x=d.match_no.astype(str) + ". " + d.label, y=d.runs, name="Runs", marker_color="#DE232D"))
    fig.update_layout(barmode="group", title=f"{bat} v {bowl}, match by match", xaxis_title="", yaxis_title="")
    return fig, f"They met in {len(d)} match(es): {int(d.balls.sum())} balls, {int(d.runs.sum())} runs, {int(d.fours.sum())} fours, {int(d.sixes.sum())} sixes, {int(d.dismissals.sum())} dismissal(s)."


def c2():
    d = vs.head(12).sort_values("balls")
    fig = px.bar(d, x="balls", y="bowler", orientation="h", color="sr", color_continuous_scale="RdYlGn", text=d.apply(lambda r: f"{int(r.runs)} off {int(r.balls)}" + (" (out)" if r.dis else ""), axis=1))
    fig.update_layout(title=f"{bat} against every bowler he faced (colour = his strike rate)", xaxis_title="Balls faced", yaxis_title="", coloraxis_colorbar=dict(title="SR"))
    q = vs[vs.balls >= 12].sort_values("sr")
    return fig, (f"{bat} faced {len(vs)} bowlers. " + (f"Hardest: {q.iloc[0].bowler} (SR {q.iloc[0].sr:.0f}); easiest: {q.iloc[-1].bowler} (SR {q.iloc[-1].sr:.0f})." if len(q) >= 2 else "Few bowlers bowled 12+ balls at him."))


def c3():
    d = bw_all.sort_values("balls", ascending=False).head(12).sort_values("balls")
    fig = px.bar(d, x="balls", y="batter", orientation="h", color="sr", color_continuous_scale="RdYlGn_r", text=d.apply(lambda r: f"{int(r.runs)} off {int(r.balls)}" + (" (out)" if r.dis else ""), axis=1))
    fig.update_layout(title=f"{bowl} against every batter he bowled at (colour = batter's strike rate)", xaxis_title="Balls bowled", yaxis_title="", coloraxis_colorbar=dict(title="SR"))
    return fig, f"{bowl} bowled at {len(bw_all)} batters and dismissed {int(bw_all.dis.sum())} of them in these duels."


def c5():
    d = P.groupby(["bowler", "wteam"]).dis.sum().reset_index().sort_values("dis").tail(10)
    fig = px.bar(d, x="dis", y="bowler", color="wteam", color_discrete_map=TEAM_COLORS, orientation="h")
    fig.update_layout(title="Bowlers with the most dismissals", xaxis_title="Dismissals", yaxis_title="")
    return fig, f"{d.iloc[-1].bowler} dismissed the most batters ({int(d.iloc[-1].dis)})."


def c6():
    d = P[P.balls >= 12].sort_values("dot_pct").tail(10)
    fig = px.bar(d, x="dot_pct", y="label", orientation="h", color_discrete_sequence=["#2673A4"], text=d.apply(lambda r: f"{r.dot_pct:.0f}% of {int(r.balls)}", axis=1))
    fig.update_layout(title="Dot-ball battles (12+ balls)", xaxis_title="Dot-ball %", yaxis_title="")
    return fig, f"The tightest duel: {d.iloc[-1].label} ({d.iloc[-1].dot_pct:.0f}% dots over {int(d.iloc[-1].balls)} balls)."


def c7():
    d = P.assign(bd=P.fours + P.sixes).sort_values("bd").tail(10)
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d.label, x=d.fours, name="Fours", orientation="h", marker_color="#2673A4"))
    fig.add_trace(go.Bar(y=d.label, x=d.sixes, name="Sixes", orientation="h", marker_color="#DE232D"))
    fig.update_layout(barmode="stack", title="Boundary battles: most fours and sixes in one duel", xaxis_title="Boundaries")
    return fig, f"{d.iloc[-1].label} produced {int(d.iloc[-1].bd)} boundaries ({int(d.iloc[-1].sixes)} sixes) over {int(d.iloc[-1].balls)} balls."


def c8():
    d = B[(B.batter_id == pair.batter_id) & (B.bowler_id == pair.bowler_id)].merge(M[["match_id", "match_no"]], on="match_id").sort_values(["match_no", "over_ball"])
    if d.empty:
        raise ValueError("no deliveries")
    com = d.commentary.fillna("").astype(str).str.slice(0, 140)
    res = np.where(d.is_wicket == 1, "WICKET", d.batter_runs.astype(int).astype(str))
    fig = go.Figure(go.Table(header=dict(values=["Match", "Over", "Runs", "Commentary"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             columnwidth=[0.6, 0.6, 0.6, 6], cells=dict(values=[d.match_no, d.over_ball, res, com], align="left", height=26)))
    fig.update_layout(title=f"Ball-by-ball: {bat} v {bowl}")
    return fig, f"{len(d)} deliveries between them: {int((d.batter_runs == 0).sum())} dots, {int((d.is_four == 1).sum())} fours, {int((d.is_six == 1).sum())} sixes, {int(d.is_wicket.sum())} wicket(s)."


block("1. The chosen duel, match by match", c1, height=380)
l, r = st.columns(2)
with l:
    block("2. The batter against every bowler", c2, height=440)
with r:
    block("3. The bowler against every batter", c3, height=440)
l, r = st.columns(2)
with l:
    block("4. Dismissal leaders", c5, height=400)
with r:
    block("5. Dot-ball battles", c6, height=400)
block("6. Boundary battles", c7, height=400)
block("7. Every ball of the chosen duel", c8, height=520)
