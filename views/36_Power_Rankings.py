import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, load_data

D = page_setup("Power Rankings", "📈", "Team strength rated match by match, counting how convincingly each match was won")
st.caption("This page always uses every match (it ignores the stage filter). Every team starts on 1500 and a win moves points from loser to winner. "
           "The margin version rewards a win by how one-sided it was; the plain version only counts who won. With 15 matches, ratings are indicative, and early matches have no history to go on.")
F = load_data()
M = F["matches"].sort_values("match_no").copy()
teams = sorted(set(M.team1) | set(M.team2))


def dominance(r):
    if r.margin_type == "wickets":                                    # chase: wickets in hand and balls to spare
        return 0.5 * r.margin / 10 + 0.5 * max(300 - r.inn2_balls, 0) / 300
    return min(1.0, r.margin / (0.5 * max(r.target - 1, 1)))          # defence: runs won by, against half the target


M["dom"] = M.apply(dominance, axis=1)


def run(use_margin, K=40):
    R = {t: 1500.0 for t in teams}
    path, rows = [dict(match_no=0, **R)], []
    for r in M.itertuples():
        a, b = r.team1, r.team2
        ea = 1 / (1 + 10 ** ((R[b] - R[a]) / 400))
        a_won = r.winner == a
        sw = 0.5 + 0.5 * r.dom if use_margin else 1.0
        sa = sw if a_won else 1 - sw
        d = K * (sa - ea)
        rows.append(dict(match_no=r.match_no, label=r.label, winner=r.winner, loser=b if a_won else a, pre_p=ea if a_won else 1 - ea, dom=r.dom))
        R[a] += d
        R[b] -= d
        path.append(dict(match_no=r.match_no, **R))
    return pd.DataFrame(path), pd.DataFrame(rows), R


path, mt, R = run(True)
_, _, Rb = run(False)
rank = pd.Series(R).sort_values(ascending=False)
rank_b = pd.Series(Rb).sort_values(ascending=False)
fin = M[M.stage == "Final"]
champ = fin.winner.iloc[0] if len(fin) else None
runner = fin.loser.iloc[0] if len(fin) else None
semi_out = set(M[M.stage == "Semi-Final"].loser)
semi_in = set(M[M.stage == "Semi-Final"].team1) | set(M[M.stage == "Semi-Final"].team2)
finish = {t: ("Champion" if t == champ else "Runner-up" if t == runner else "Semi-final" if t in semi_out else "Group stage") for t in teams}
top4 = set(rank.index[:4])
up = mt.sort_values("pre_p").iloc[0]
toss = (mt.pre_p - 0.5).abs() < 1e-9
fav, ups = int((mt.pre_p > 0.5).sum()), int((mt.pre_p < 0.5).sum())

kpi_row([("🥇", "Top-rated team", f"{rank.index[0]} ({rank.iloc[0]:.0f})"),
         ("🏆", "Champion's rank", f"{list(rank.index).index(champ) + 1} of {len(rank)}" if champ else "n/a"),
         ("🎯", "Favourite won", f"{fav} of {fav + ups} matches (+{int(toss.sum())} toss-ups)"),
         ("📏", "Rating spread", f"{rank.iloc[0] - rank.iloc[-1]:.0f} points"),
         ("🧮", "Top 4 by rating = the semi-finalists?", "Yes" if top4 == semi_in else f"{len(top4 & semi_in)} of 4")])

takeaways([f"After {len(M)} matches the strongest side by margin-adjusted rating is <b>{rank.index[0]}</b> ({rank.iloc[0]:.0f}); "
           + (f"the champion, <b>{champ}</b>, ranks <b>{list(rank.index).index(champ) + 1}</b>." if champ else ""),
           (f"The biggest upset was <b>{up.winner}</b> beating <b>{up.loser}</b>, a result the ratings gave only a <b>{up.pre_p * 100:.0f}%</b> chance." if up.pre_p < 0.42 else
            f"No result was a real shock: the lowest pre-match chance for any winner was {up.pre_p * 100:.0f}%. The favourite won {fav} of the {fav + ups} matches that were not toss-ups.")])


def c1():
    d = path.melt(id_vars="match_no", var_name="team", value_name="rating")
    fig = px.line(d, x="match_no", y="rating", color="team", color_discrete_map=TEAM_COLORS, markers=True)
    fig.add_hline(y=1500, line_dash="dot")
    fig.update_layout(title="Power ratings after every match", xaxis_title="Match number", yaxis_title="Rating (start 1500)")
    big = path.iloc[1:].set_index("match_no")[teams].diff().abs().stack().sort_values().index[-1] if len(path) > 2 else None
    return fig, (f"{rank.index[0]} finished top on {rank.iloc[0]:.0f} and {rank.index[-1]} bottom on {rank.iloc[-1]:.0f}. "
                 + (f"The biggest single-match swing was for {big[1]} after match {big[0]}." if big else ""))


def c2():
    d = rank.rename("rating").reset_index().rename(columns={"index": "team"})
    d["finish"] = d.team.map(finish)
    d = d.sort_values("rating")
    fig = px.bar(d, x="rating", y="team", orientation="h", color="team", color_discrete_map=TEAM_COLORS, text=d.apply(lambda r: f"{r.rating:.0f} | {r.finish}", axis=1))
    fig.update_layout(title="Final power ranking, with how far each team actually went", xaxis_title="Rating", yaxis_title="", showlegend=False, xaxis_range=[min(1400, d.rating.min() - 30), d.rating.max() + 60])
    miss = [t for t in teams if (t in semi_in) != (t in top4)]
    return fig, ("The top four by rating are the four semi-finalists." if not miss else f"Rating and results disagree for: {', '.join(short(t) for t in miss)}.")


def c3():
    d = mt.sort_values("pre_p").copy()
    d["lab"] = d.match_no.astype(str) + ". " + d.winner.map(short) + " beat " + d.loser.map(short)
    d["pre"] = d.pre_p * 100
    fig = px.bar(d, x="pre", y="lab", orientation="h", text=d.pre.map(lambda v: f"{v:.0f}%"), color="pre", color_continuous_scale="RdYlGn", range_color=[20, 80])
    fig.add_vline(x=50, line_dash="dot")
    fig.update_layout(title="Pre-match chance given to the winner of each match", xaxis_title="Winner's chance before the match (%)", yaxis_title="", coloraxis_showscale=False)
    early = int((d.match_no <= 4).sum())
    return fig, (f"{int((d.pre < 50 - 1e-6).sum())} of {len(d)} results went against the ratings and {int(((d.pre - 50).abs() < 1e-6).sum())} were pure toss-ups (both teams still on 1500). "
                 f"The lowest chance given to a winner was {d.iloc[0].pre:.0f}% ({d.iloc[0].winner} over {d.iloc[0].loser}); ratings only spread by {rank.iloc[0] - rank.iloc[-1]:.0f} points, so none of these is a shock.")


def c4():
    rows = []
    for t in teams:
        ms = M[(M.team1 == t) | (M.team2 == t)]
        opp = [m.team2 if m.team1 == t else m.team1 for m in ms.itertuples()]
        rows.append(dict(team=t, own=R[t], sos=np.mean([R[o] for o in opp]), n=len(opp)))
    d = pd.DataFrame(rows)
    fig = px.scatter(d, x="own", y="sos", color="team", color_discrete_map=TEAM_COLORS, text=d.team.map(short), size=d.n * 6)
    fig.update_traces(textposition="top center")
    fig.add_hline(y=1500, line_dash="dot")
    fig.update_layout(title="Strength of schedule: own rating vs the average rating of opponents faced", xaxis_title="Own final rating", yaxis_title="Average opponent rating", showlegend=False)
    t = d.sort_values("sos")
    return fig, f"Toughest draw: {t.iloc[-1].team} (opponents averaged {t.iloc[-1].sos:.0f}); easiest: {t.iloc[0].team} ({t.iloc[0].sos:.0f}). Group opponents are the same for every team in a group, so this mostly reflects the knockouts."


def c5():
    d = pd.DataFrame({"team": teams})
    d["margin"] = d.team.map({t: i + 1 for i, t in enumerate(rank.index)})
    d["plain"] = d.team.map({t: i + 1 for i, t in enumerate(rank_b.index)})
    d = d.sort_values("margin")
    fig = go.Figure()
    for r in d.itertuples():
        fig.add_trace(go.Scatter(x=[r.plain, r.margin], y=[short(r.team)] * 2, mode="lines", line=dict(color="#868E96", width=3), showlegend=False))
    fig.add_trace(go.Scatter(x=d.plain, y=d.team.map(short), mode="markers", name="Wins and losses only", marker=dict(size=13, color="#868E96")))
    fig.add_trace(go.Scatter(x=d.margin, y=d.team.map(short), mode="markers", name="Counting margin", marker=dict(size=13, color="#DE232D")))
    fig.update_layout(title="Does margin of victory change the ranking?", xaxis_title="Rank (1 = strongest)", yaxis_title="", xaxis=dict(autorange="reversed", dtick=1))
    mv = d[d.margin != d.plain]
    return fig, (f"Counting margin of victory changes {len(mv)} of {len(d)} teams' positions" + (": " + ", ".join(f"{short(r.team)} ({int(r.plain)} to {int(r.margin)})" for r in mv.itertuples()) + "." if len(mv) else "."))


def c6():
    t = list(rank.index)
    z = np.array([[1 / (1 + 10 ** ((R[b] - R[a]) / 400)) * 100 if a != b else np.nan for b in t] for a in t])
    fig = go.Figure(go.Heatmap(z=z, x=[short(x) for x in t], y=[short(x) for x in t], colorscale="RdYlGn", zmin=20, zmax=80, text=np.round(z, 0), texttemplate="%{text}", colorbar=dict(title="Win %")))
    fig.update_layout(title="If they met tomorrow: chance the row team beats the column team", xaxis_title="Opponent", yaxis_title="", yaxis_autorange="reversed")
    return fig, f"On final ratings {t[0]} would be a {z[0, 1]:.0f}% favourite over {t[1]} and {z[0, -1]:.0f}% over {t[-1]}."


l, r = st.columns(2)
with l:
    block("1. The rating race", c1, height=420)
with r:
    block("2. Power ranking vs how far each team went", c2, height=420)
l, r = st.columns(2)
with l:
    block("3. Were the results expected?", c3, height=480)
with r:
    block("4. Strength of schedule", c4, height=480)
l, r = st.columns(2)
with l:
    block("5. Does margin of victory change the picture?", c5, height=420)
with r:
    block("6. If they met tomorrow", c6, height=480)
