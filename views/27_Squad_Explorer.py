import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS

D = page_setup("Squad Explorer", "👥", "Pick a team and see its squad, who did the work and how each match went")
M, I, BT, BW, SQ, PL, FD = D["matches"], D["innings"], D["batting"], D["bowling"], D["squads"], D["players"], D["fielding"]
BTOT, WTOT = D["bat_tot"], D["bowl_tot"]

teams = sorted(D["teams"].team_name)
fin = D["matches_all"][D["matches_all"].stage == "Final"]
default = teams.index(fin.iloc[0].winner) if len(fin) and fin.iloc[0].winner in teams else 0
T = st.sidebar.selectbox("Team", teams, index=default)
col = TEAM_COLORS.get(T, "#1D2B5A")

pl = PL[PL.team_name == T].copy()
pl["role"] = pl.role.fillna("Unknown")
bt, bw = BTOT[BTOT.team == T], WTOT[WTOT.team == T]
mt = M[(M.team1 == T) | (M.team2 == T)].sort_values("match_no")
if mt.empty:
    st.info("This team has no matches in the selected stages.")
    st.stop()
won = int((mt.winner == T).sum())
caps = SQ[(SQ.team_name == T) & (SQ.is_captain == 1)].player.str.replace(r"\s*\([^)]*\)", "", regex=True).str.strip()
cap_txt = " / ".join(pd.unique(caps.str.lower().map(dict(zip(caps.str.lower(), caps))))) if len(caps) else "n/a"
tb = bt.sort_values("runs", ascending=False).head(1)
tw = bw.sort_values("wkts", ascending=False).head(1)

kpi_row([("👥", "Squad size", len(pl)), ("📈", "Record", f"{won} won, {len(mt) - won} lost"),
         ("🧢", "Captain", cap_txt), ("🏏", "Runs | wickets", f"{int(bt.runs.sum()):,} | {int(bw.wkts.sum())}"),
         ("⭐", f"Top scorer ({int(tb.iloc[0].runs)} runs)" if len(tb) else "Top scorer", tb.iloc[0]["name"] if len(tb) else "n/a"),
         ("🎯", f"Top wicket-taker ({int(tw.iloc[0].wkts)})" if len(tw) else "Top wicket-taker", tw.iloc[0]["name"] if len(tw) else "n/a")])

share = tb.iloc[0].runs / bt.runs.sum() * 100 if len(tb) and bt.runs.sum() else 0
takeaways([f"<b>{T}</b> won {won} of {len(mt)} matches with a squad of {len(pl)}. "
           f"{len(bt)} players batted and {len(bw)} bowled.",
           f"The top scorer, {tb.iloc[0]['name']}, made {share:.0f}% of the team's runs." if len(tb) else None])


def c1():
    d = pl.groupby("role").agg(n=("name", "size"), who=("name", lambda s: ", ".join(s.head(4)) + ("..." if len(s) > 4 else ""))).reset_index().sort_values("n")
    fig = px.bar(d, x="n", y="role", orientation="h", hover_data=["who"], color_discrete_sequence=[col])
    fig.update_layout(title="Squad by role", xaxis_title="Players", yaxis_title="")
    return fig, f"The squad had {len(pl)} players: " + ", ".join(f"{r.role.lower()} ({int(r.n)})" for r in d.sort_values("n", ascending=False).itertuples()) + "."


def c2():
    d = bt.sort_values("runs", ascending=False).head(10).sort_values("runs")
    fig = px.bar(d, x="runs", y="name", orientation="h", color_discrete_sequence=[col], text=d.apply(lambda r: f"{int(r.runs)} (SR {r.sr:.0f})", axis=1))
    fig.update_layout(title="Runs by player", xaxis_title="Runs", yaxis_title="")
    top3 = bt.sort_values("runs", ascending=False).head(3).runs.sum() / bt.runs.sum() * 100
    return fig, f"The top three batters made {top3:.0f}% of the team's runs."


def c3():
    d = bw.sort_values(["wkts", "econ"], ascending=[False, True]).head(10).sort_values("wkts")
    fig = px.bar(d, x="wkts", y="name", orientation="h", color="group", color_discrete_map={"Pace": "#F78225", "Spin": "#2673A4"},
                 text=d.apply(lambda r: f"{int(r.wkts)} (econ {r.econ:.2f})", axis=1))
    fig.update_layout(title="Wickets by bowler", xaxis_title="Wickets", yaxis_title="")
    pace, spin = bw[bw.group == "Pace"].wkts.sum(), bw[bw.group == "Spin"].wkts.sum()
    return fig, f"Pace bowlers took {int(pace)} wickets and spin {int(spin)}."


def c4():
    g = BT[BT.team == T].groupby("name").agg(pos=("batting_pos", "mean"), runs=("runs", "sum"), balls=("balls", "sum"), inns=("runs", "size")).reset_index()
    fig = px.scatter(g, x="pos", y="runs", size=g.balls + 4, hover_name="name", color_discrete_sequence=[col], text="name")
    fig.update_traces(textposition="top center")
    fig.update_layout(title="Batting order vs runs (bubble = balls faced)", xaxis_title="Average batting position", yaxis_title="Runs")
    o = g[g.pos <= 3].runs.sum() / g.runs.sum() * 100
    return fig, f"Batters who usually came in at 1-3 scored {o:.0f}% of the team's runs."


def c5():
    n = SQ[SQ.team_name == T].groupby("player_id").match_id.nunique()
    d = pl.assign(app=pl.player_id.map(n).fillna(0)).sort_values("app")
    fig = px.bar(d, x="app", y="name", orientation="h", color_discrete_sequence=[col])
    fig.update_layout(title="Appearances (matches in the squad list)", xaxis_title="Matches", yaxis_title="")
    return fig, f"{int((d.app == len(mt)).sum())} players were in the squad for every match; {int((d.app == 0).sum())} did not appear."


def c6():
    a = pl.batting_style.fillna("Unknown").value_counts().rename_axis("style").reset_index(name="n").assign(kind="Batting style")
    b = pl.bowler_group.fillna("Did not bowl").value_counts().rename_axis("style").reset_index(name="n").assign(kind="Bowling type")
    d = pd.concat([a, b])
    fig = px.bar(d, x="n", y="style", color="kind", orientation="h", facet_row="kind", color_discrete_sequence=[col, "#868E96"])
    fig.update_yaxes(matches=None)
    fig.update_layout(title="Batting hand and bowling type mix", showlegend=False, xaxis_title="Players", yaxis_title="")
    lh = a[a["style"].str.contains("Left", na=False)].n.sum()
    return fig, f"{int(lh)} of {len(pl)} players bat left-handed; {int((pl.bowler_group == 'Spin').sum())} are spinners and {int((pl.bowler_group == 'Pace').sum())} pace bowlers."


def c7():
    rows = []
    for r in mt.itertuples():
        i = I[I.match_id == r.match_id]
        mine, theirs = i[i.team == T], i[i.team != T]
        if len(mine) and len(theirs):
            rows.append(dict(m=f"{r.match_no}. v {short(theirs.iloc[0].team)}", Scored=int(mine.iloc[0].runs), Conceded=int(theirs.iloc[0].runs), won=r.winner == T))
    d = pd.DataFrame(rows)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d.m, y=d.Scored, name="Runs scored", marker_color=col))
    fig.add_trace(go.Bar(x=d.m, y=d.Conceded, name="Runs conceded", marker_color="#868E96"))
    fig.update_layout(barmode="group", title="Runs scored and conceded, match by match", xaxis_title="", yaxis_title="Runs")
    return fig, f"Runs scored minus runs conceded ranged from {int((d.Scored - d.Conceded).min()):+d} to {int((d.Scored - d.Conceded).max()):+d} per match (a chase that stops at the target shows a small gap). Average score {d.Scored.mean():.0f}, average conceded {d.Conceded.mean():.0f}."


def c8():
    f = FD[(FD.fielder_team == T) & (FD.is_sub == False)]
    g = f.groupby(["fielder", "dismissal_type"]).size().reset_index(name="n")
    tot = g.groupby("fielder").n.sum().sort_values().tail(8).index
    g = g[g.fielder.isin(tot)]
    fig = px.bar(g, x="n", y="fielder", color="dismissal_type", orientation="h", color_discrete_sequence=["#2673A4", "#DE232D", "#FEC119", "#3E9B4F"])
    fig.update_layout(title="Fielding: dismissals by fielder", xaxis_title="Dismissals", yaxis_title="")
    return fig, f"{int(f.shape[0])} dismissals were credited to {T} fielders ({int((f.dismissal_type.str.contains('Catch')).sum())} catches)."


l, r = st.columns(2)
with l:
    block("1. The squad by role", c1, height=380)
with r:
    block("2. Who scored the runs", c2, height=380)
l, r = st.columns(2)
with l:
    block("3. Who took the wickets", c3, height=380)
with r:
    block("4. Batting order and runs", c4, height=380)
l, r = st.columns(2)
with l:
    block("5. Who played", c5, height=420)
with r:
    block("6. Hand and bowling type", c6, height=420)
l, r = st.columns(2)
with l:
    block("7. Match by match", c7, height=380)
with r:
    block("8. Fielding", c8, height=380)
