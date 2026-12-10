import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS

D = page_setup("Captains & Leadership", "🧢", "How each captain led: with the bat, with the ball and at the toss")
M, I, BT, BW, SQ = D["matches"], D["innings"], D["batting"], D["bowling"], D["squads"]

cap = SQ[SQ.is_captain == 1].drop_duplicates(["match_id", "team_name"]).copy()
if cap.empty:
    st.info("No captain information for the selected stages.")
    st.stop()
cap["name"] = cap.player.str.replace(r"\s*\([^)]*\)", "", regex=True).str.strip()
cap["key"] = cap.name.str.lower().str.replace(r"[^a-z]", "", regex=True)      # one key per person even if the feed spells a name two ways
cap["team"] = cap.team_name
cap = cap.merge(M[["match_id", "match_no", "label", "winner", "toss_winner", "toss_decision", "chase_win", "result"]], on="match_id", how="left")
cap["won"] = cap.winner == cap.team
cap["toss_won"] = cap.toss_winner == cap.team
nm = cap.groupby("key").name.first()

st.caption("Captains come from each match's squad list (the (c) flag). Spelling variants are merged into one person. "
           "A captain plays only 3 to 5 matches here, so everything below describes this event and does not prove that captaincy caused a result.")

keys = cap.groupby(["key", "team"]).agg(name=("name", "first"), matches=("match_id", "nunique"), wins=("won", "sum")).reset_index()
ck = cap[["match_id", "player_id", "key", "name", "team"]].rename(columns={"name": "cap_name", "team": "cteam"})

cb = BT.merge(ck, on=["match_id", "player_id"], how="inner").merge(M[["match_id", "match_no"]], on="match_id", how="left")
cb["out"] = cb["out"].astype(int)
CB = cb.groupby(["key", "cteam"]).agg(name=("cap_name", "first"), inns=("runs", "size"), runs=("runs", "sum"), balls=("balls", "sum"),
                                      outs=("out", "sum"), hs=("runs", "max"), pos=("batting_pos", "mean")).reset_index()
CB["sr"] = CB.runs / CB.balls.replace(0, np.nan) * 100
CB["avg"] = CB.runs / CB.outs.replace(0, np.nan)

cid = cap[["match_id", "team", "player_id"]].rename(columns={"player_id": "cap_id"})
rt = BT.merge(cid, on=["match_id", "team"], how="inner")
rt = rt[rt.player_id != rt.cap_id]
RT = rt.groupby("team").agg(r_runs=("runs", "sum"), r_balls=("balls", "sum"), r_inns=("runs", "size")).reset_index()
RT["r_sr"] = RT.r_runs / RT.r_balls.replace(0, np.nan) * 100

tt = cap.merge(I[["match_id", "team", "runs"]].rename(columns={"runs": "team_total"}), on=["match_id", "team"], how="inner")
TT = tt.groupby(["key", "team"]).team_total.sum().reset_index().rename(columns={"team": "cteam"})
CB = CB.merge(TT, on=["key", "cteam"], how="left")
CB["share"] = CB.runs / CB.team_total.replace(0, np.nan) * 100

multi = keys.groupby("team").key.nunique()
multi = multi[multi > 1]
toss_c = cap[cap.toss_won]
field_pct = (toss_c.toss_decision == "Field").mean() * 100 if len(toss_c) else float("nan")
top = CB.sort_values("runs", ascending=False).iloc[0] if len(CB) else None
most_w = keys.sort_values(["wins", "matches"], ascending=[False, True]).iloc[0]

kpi_row([("🧢", "Captains", keys.key.nunique()),
         ("🥇", "Most wins as captain", f"{most_w['name']} ({int(most_w.wins)} of {int(most_w.matches)})"),
         ("🏏", "Top-scoring captain", f"{top['name']} ({int(top.runs)})" if top is not None else "n/a"),
         ("🔁", "Teams that changed captain", len(multi), "Teams with more than one named captain across their matches"),
         ("🪙", "Toss-winning captains who fielded", f"{field_pct:.0f}%" if len(toss_c) else "n/a")])

tk = []
if top is not None:
    cap_rpi = CB.runs.sum() / max(CB.inns.sum(), 1)
    rest_rpi = RT.r_runs.sum() / max(RT.r_inns.sum(), 1)
    tk.append(f"<b>{top['name']}</b> ({short(top.cteam)}) scored the most runs of any captain: <b>{int(top.runs)}</b> at a strike rate of {top.sr:.0f}.")
    tk.append(f"Captains averaged <b>{cap_rpi:.1f}</b> runs an innings, against {rest_rpi:.1f} for the other batters in their sides.")
if len(multi):
    for t_ in multi.index:
        names = ", ".join(keys[keys.team == t_].sort_values("matches", ascending=False).name)
        tk.append(f"<b>{t_}</b> used {multi[t_]} captains: {names}. Every other side kept one captain all event.")
else:
    tk.append("Every team kept the same captain throughout.")
takeaways(tk)


def c1():
    d = CB.sort_values("runs", ascending=False)
    fig = px.bar(d, x="name", y="runs", color="cteam", color_discrete_map=TEAM_COLORS, text=d.apply(lambda r: f"{int(r.runs)} (SR {r.sr:.0f})", axis=1))
    fig.update_layout(title="Runs scored by each captain", xaxis_title="", yaxis_title="Runs", showlegend=True)
    fig.update_traces(textposition="outside")
    txt = (f"{d.iloc[0]['name']} led the captains with {int(d.iloc[0].runs)} runs; {d.iloc[-1]['name']} scored the fewest ({int(d.iloc[-1].runs)}). "
           f"Highest single score by a captain: {int(d.hs.max())} ({d.sort_values('hs').iloc[-1]['name']}).")
    return fig, txt


def c2():
    d = CB.merge(RT, left_on="cteam", right_on="team", how="left").sort_values("sr")
    fig = go.Figure()
    fig.add_trace(go.Bar(x=d["name"], y=d.sr, name="Captain", marker_color="#DE232D"))
    fig.add_trace(go.Bar(x=d["name"], y=d.r_sr, name="Rest of the team", marker_color="#1D2B5A"))
    fig.update_layout(barmode="group", title="Strike rate: captain vs the rest of his batting line-up", yaxis_title="Strike rate")
    n = int((d.sr > d.r_sr).sum())
    txt = (f"The captain scored faster than his team-mates in {n} of {len(d)} cases. "
           f"Biggest gap in the captain's favour: {d.assign(g=d.sr - d.r_sr).sort_values('g').iloc[-1]['name']}.")
    return fig, txt


def c3():
    d = CB.dropna(subset=["share"]).sort_values("share")
    fig = px.bar(d, x="share", y="name", color="cteam", color_discrete_map=TEAM_COLORS, orientation="h",
                 text=d.share.map(lambda v: f"{v:.0f}%"))
    fig.add_vline(x=100 / 11, line_dash="dash", annotation_text="equal share (1 in 11)", annotation_position="top")
    fig.update_layout(title="Captain's share of his team's runs (in the matches he captained)", xaxis_title="% of team runs", yaxis_title="")
    return fig, (f"{d.iloc[-1]['name']} carried the most of his side's batting ({d.iloc[-1].share:.0f}% of the runs); "
                 f"{int((d.share > 100 / 11).sum())} of {len(d)} captains scored more than an equal 1-in-11 share.")


def c4():
    fig = px.scatter(cb, x="match_no", y="batting_pos", color="cteam", color_discrete_map=TEAM_COLORS, size=cb.runs + 6,
                     hover_name="cap_name", hover_data=["runs", "balls"])
    fig.update_yaxes(autorange="reversed", title="Batting position (1 = opener)")
    fig.update_layout(title="Where each captain batted, match by match (bubble = runs)", xaxis_title="Match number")
    top3 = (cb.groupby("key").batting_pos.min() <= 3).sum()
    return fig, (f"Captains batted at a median position of {cb.batting_pos.median():.0f}; {int(top3)} of {cb.key.nunique()} batted in the top three at least once.")


def c5():
    bw = BW.merge(ck[["match_id", "player_id", "key", "cap_name", "cteam"]], on=["match_id", "player_id"], how="inner")
    if bw.empty:
        raise ValueError("no captain bowled")
    g = bw.groupby(["key", "cteam"]).agg(name=("cap_name", "first"), balls=("legal_balls", "sum"), runs=("runs", "sum"), wkts=("wickets", "sum")).reset_index()
    g["econ"] = g.runs / (g.balls / 6)
    fig = px.bar(g.sort_values("wkts"), x="wkts", y="name", color="cteam", color_discrete_map=TEAM_COLORS, orientation="h",
                 text=g.sort_values("wkts").apply(lambda r: f"{int(r.wkts)} wkts, econ {r.econ:.2f} ({r.balls / 6:.1f} ov)", axis=1))
    fig.update_layout(title="Captains who also bowled", xaxis_title="Wickets", yaxis_title="")
    b = g.sort_values("wkts").iloc[-1]
    return fig, f"{len(g)} captains bowled. {b['name']} took {int(b.wkts)} wickets at an economy of {b.econ:.2f}."


def c6():
    cap["tcat"] = np.where(~cap.toss_won, "Lost the toss", np.where(cap.toss_decision == "Field", "Won toss, chose to field", "Won toss, chose to bat"))
    g = cap.groupby(["team", "tcat"]).size().reset_index(name="n")
    g["t"] = g.team.map(short)
    fig = px.bar(g, x="t", y="n", color="tcat", color_discrete_map={"Lost the toss": "#868E96", "Won toss, chose to field": "#2673A4", "Won toss, chose to bat": "#F78225"})
    fig.update_layout(title="The toss for each captain", xaxis_title="", yaxis_title="Matches")
    w = cap[cap.toss_won]
    f = w[w.toss_decision == "Field"]
    txt = (f"Captains who won the toss chose to field {len(f)} of {len(w)} times and won {int(f.won.sum())} of those. "
           f"When they chose to bat they won {int(w[w.toss_decision == 'Bat'].won.sum())} of {int((w.toss_decision == 'Bat').sum())}.")
    return fig, txt


def c7():
    g = cb.groupby(["key", "won"]).runs.mean().unstack().reindex(columns=[True, False])
    g.index = g.index.map(nm)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=g.index, y=g[True], name="In wins", marker_color="#3E9B4F"))
    fig.add_trace(go.Bar(x=g.index, y=g[False], name="In losses", marker_color="#DE232D"))
    fig.update_layout(barmode="group", title="Average captain's score in wins and in losses", yaxis_title="Runs")
    gap = (g[True] - g[False]).dropna().sort_values()
    return fig, (f"{gap.index[-1]} scored {gap.iloc[-1]:+.0f} more runs on average in wins than in losses; the reverse for {gap.index[0]} ({gap.iloc[0]:+.0f}). "
                 "With 3-5 innings each, one big score swings these bars.")


def c8():
    d = cap.merge(cb[["match_id", "key", "runs", "balls", "batting_pos"]], on=["match_id", "key"], how="left").sort_values(["match_no", "team"])
    cells = [d.match_no.astype(str) + ". " + d.label, d.team, d.name, np.where(d.won, "Won", "Lost"),
             d.apply(lambda r: "did not bat" if pd.isna(r.runs) else f"{int(r.runs)} off {int(r.balls)} (no. {int(r.batting_pos)})", axis=1)]
    fig = go.Figure(go.Table(header=dict(values=["Match", "Team", "Captain", "Result", "Captain's innings"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             cells=dict(values=cells, align="left", height=26)))
    fig.update_layout(title="Captain log: every captain in every match")
    return fig, (f"{len(d)} captain appearances. " + (f"Only {', '.join(multi.index)} changed captain." if len(multi) else "No team changed captain."))


block("1. Runs by captain", c1)
l, r = st.columns(2)
with l:
    block("2. Captain vs the rest of the line-up", c2, height=400)
with r:
    block("3. How much of the batting each captain carried", c3, height=400)
l, r = st.columns(2)
with l:
    block("4. Where captains batted", c4, height=400)
with r:
    block("5. Captains with the ball", c5, height=400)
l, r = st.columns(2)
with l:
    block("6. The toss", c6, height=400)
with r:
    block("7. Captain's score in wins vs losses", c7, height=400)
block("8. The captain log", c8, height=560)
