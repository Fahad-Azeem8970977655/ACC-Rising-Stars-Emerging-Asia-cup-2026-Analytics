import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, PHASE_COLORS

D = page_setup("Officials & Conditions", "🧑‍⚖️", "Who stood in which match, and what the schedule looked like")
M, E, B = D["matches"], D["extras"], D["balls"]
st.caption("With 15 matches and 3 to 7 officials per role, any gap between umpires mostly reflects which teams and pitch they were given, not their decisions. "
           "Treat this page as description only.")

base = M[["match_id", "match_no", "label", "gname", "start", "date", "total_runs", "chase_win", "stage"]].copy()
rows = []
for role, c in [("On-field umpire", "umpire1"), ("On-field umpire", "umpire2"), ("TV umpire", "tv_umpire"), ("Referee", "referee")]:
    t = base.copy()
    t["role"], t["official"] = role, M[c].astype(str).str.strip().values
    rows.append(t)
L = pd.concat(rows)
L = L[L.official.notna() & (L.official != "nan") & (L.official != "")]
if L.empty:
    st.info("No official information for the selected stages.")
    st.stop()

ex = E.assign(wnb=E.wides + E.no_balls).groupby("match_id").agg(wnb=("wnb", "sum"), innings=("innings", "size")).reset_index()
ex["wnb_inn"] = ex.wnb / ex.innings
wk = B[B.is_wicket == 1]
wk = wk[wk.wicket_type != "Run Out"]
lb = wk.groupby("match_id").agg(wk=("is_wicket", "size"), lbw=("wicket_type", lambda s: int((s == "Leg Before Wicket").sum()))).reset_index()
U = L[L.role == "On-field umpire"].merge(ex[["match_id", "wnb_inn"]], on="match_id", how="left").merge(lb, on="match_id", how="left")

n_off = L.official.nunique()
busiest = L[L.role == "On-field umpire"].official.value_counts()
kpi_row([("🧑‍⚖️", "Officials used", n_off), ("🏏", "On-field umpires", L[L.role == "On-field umpire"].official.nunique()),
         ("📺", "TV umpires", L[L.role == "TV umpire"].official.nunique()), ("📋", "Match referees", L[L.role == "Referee"].official.nunique()),
         ("🥇", "Busiest on-field umpire", f"{busiest.index[0]} ({int(busiest.iloc[0])} matches)")])

takeaways([f"{n_off} officials worked the {len(M)} matches; the busiest on-field umpire was <b>{busiest.index[0]}</b> with {int(busiest.iloc[0])} matches.",
           f"Matches started at {', '.join(sorted(M.start.unique()))}; the schedule ran from {M.date.min():%d %b} to {M.date.max():%d %b}."])


def c1():
    g = L.groupby(["official", "role"]).size().reset_index(name="n")
    order = g.groupby("official").n.sum().sort_values().index
    fig = px.bar(g, x="n", y="official", color="role", orientation="h", category_orders={"official": list(order)},
                 color_discrete_map={"On-field umpire": "#1D2B5A", "TV umpire": "#2673A4", "Referee": "#DE232D"})
    fig.update_layout(title="Appointments by official", xaxis_title="Matches", yaxis_title="")
    return fig, f"{len(order)} officials; {order[-1]} had the most appointments across all roles ({int(g[g.official == order[-1]].n.sum())})."


def c2():
    d = M.sort_values("match_no")
    fig = go.Figure(go.Table(header=dict(values=["Match", "Ground", "On-field umpires", "TV umpire", "Referee"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             cells=dict(values=[d.match_no.astype(str) + ". " + d.label, d.gname + " " + d.start, d.umpire1.astype(str) + " & " + d.umpire2.astype(str),
                                                d.tv_umpire, d.referee], align="left", height=26)))
    fig.update_layout(title="Who officiated every match")
    return fig, f"{len(d)} matches listed. Click a column header to sort."


def c3():
    g = U.groupby("official").agg(avg=("total_runs", "mean"), n=("match_id", "nunique")).reset_index().sort_values("avg")
    fig = px.bar(g, x="avg", y="official", orientation="h", text=g.apply(lambda r: f"{r.avg:.0f} ({int(r.n)} matches)", axis=1), color_discrete_sequence=["#2673A4"])
    fig.add_vline(x=M.total_runs.mean(), line_dash="dash", annotation_text="all matches", annotation_position="top")
    fig.update_layout(title="Average runs per match, by on-field umpire", xaxis_title="Runs per match", yaxis_title="")
    return fig, (f"Matches stood in by {g.iloc[-1].official} averaged {g.iloc[-1].avg:.0f} runs, by {g.iloc[0].official} {g.iloc[0].avg:.0f}: "
                 "a gap this size is easily explained by which teams played.")


def c4():
    g = U.groupby("official").agg(w=("wnb_inn", "mean"), n=("match_id", "nunique")).reset_index().sort_values("w")
    fig = px.bar(g, x="w", y="official", orientation="h", text=g.apply(lambda r: f"{r.w:.1f} ({int(r.n)})", axis=1), color_discrete_sequence=["#F78225"])
    fig.add_vline(x=U.wnb_inn.mean(), line_dash="dash", annotation_text="average", annotation_position="top")
    fig.update_layout(title="Wides and no-balls per innings, by on-field umpire", xaxis_title="Wides + no-balls per innings", yaxis_title="")
    return fig, f"The field average is {U.wnb_inn.mean():.1f} wides and no-balls an innings; the range across umpires runs from {g.w.min():.1f} to {g.w.max():.1f}."


def c5():
    g = U.dropna(subset=["wk"]).groupby("official").agg(l=("lbw", "sum"), w=("wk", "sum"), n=("match_id", "nunique")).reset_index()
    g["share"] = g.l / g.w * 100
    g = g.sort_values("share")
    fig = px.bar(g, x="share", y="official", orientation="h", text=g.apply(lambda r: f"{r.share:.0f}% ({int(r.l)} of {int(r.w)})", axis=1), color_discrete_sequence=["#5B2C83"])
    fig.add_vline(x=U.lbw.sum() / U.wk.sum() * 100, line_dash="dash", annotation_text="all", annotation_position="top")
    fig.update_layout(title="LBW share of dismissals (run-outs excluded), by on-field umpire", xaxis_title="% of dismissals that were LBW", yaxis_title="")
    return fig, f"LBW made up {U.lbw.sum() / U.wk.sum() * 100:.0f}% of dismissals overall; per umpire it ranges from {g.share.min():.0f}% to {g.share.max():.0f}% on small totals, so this is not evidence of bias."


def c6():
    R = L[L.role == "Referee"].groupby("official").agg(n=("match_id", "nunique"), avg=("total_runs", "mean"), chase=("chase_win", "mean")).reset_index()
    fig = go.Figure()
    fig.add_trace(go.Bar(x=R.official, y=R.avg, name="Average runs per match", marker_color="#1D2B5A"))
    fig.add_trace(go.Bar(x=R.official, y=R.chase * 100, name="Chasing side won (%)", marker_color="#DE232D"))
    fig.update_layout(barmode="group", title="Matches by referee", yaxis_title="")
    return fig, "Referees: " + "; ".join(f"{r.official} ({int(r.n)} matches)" for r in R.itertuples()) + "."


def c7():
    d = M.copy()
    d["day"] = d.date.dt.strftime("%d %b")
    fig = px.scatter(d, x="day", y="start", size="total_runs", color="gname", hover_name="label", color_discrete_sequence=["#2673A4", "#DE232D"],
                     category_orders={"day": list(d.sort_values("date").day.unique())})
    fig.update_layout(title="The schedule: day, start time and ground (bubble = runs in the match)", xaxis_title="", yaxis_title="Start time")
    per = d.groupby("day").size()
    return fig, f"{len(per)} match days; the busiest days had {int(per.max())} matches. Knockout days had one match each."


block("1. Appointments", c1, height=460)
block("2. Match-by-match appointments", c2, height=560)
l, r = st.columns(2)
with l:
    block("3. Runs per match by umpire", c3, height=400)
with r:
    block("4. Wides and no-balls by umpire", c4, height=400)
l, r = st.columns(2)
with l:
    block("5. LBW share by umpire", c5, height=400)
with r:
    block("6. Matches by referee", c6, height=400)
block("7. The schedule", c7, height=380)
