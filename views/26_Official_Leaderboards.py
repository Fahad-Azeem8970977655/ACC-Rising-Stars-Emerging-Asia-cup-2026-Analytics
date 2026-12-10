import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, raw_sheet, load_data

D = page_setup("Official Leaderboards & Awards", "🥇", "ACC's own tournament tables, checked against our ball-by-ball totals")
st.caption("These tables come straight from the ACC feed and cover the whole event, so the stage filter does not apply here. "
           "The last chart checks the official numbers against totals rebuilt from the ball-by-ball data.")

TR, MW = raw_sheet("ACC_TopRunScorers"), raw_sheet("ACC_MostWickets")
KB, KW, TB = raw_sheet("ACC_Key_Batting"), raw_sheet("ACC_Key_Bowling"), raw_sheet("ACC_Tournament_Bat_Stats").iloc[0]
F = load_data()
MA = D["matches_all"]
hi_inn = F["innings"].sort_values("runs", ascending=False).iloc[0]

for c in ["TotalRuns", "Balls", "StrikeRate", "Fours", "Sixes", "FiftyPlusRuns", "Centuries", "Matches", "Innings"]:
    TR[c] = pd.to_numeric(TR[c], errors="coerce")
TR["hs"] = pd.to_numeric(TR.HighestScore.astype(str).str.extract(r"(\d+)")[0], errors="coerce")
for c in ["Wickets", "EconomyRate", "BowlingAverage", "Maidens", "FourWickets", "FiveWickets", "Matches", "LegalBallsBowled"]:
    MW[c] = pd.to_numeric(MW[c], errors="coerce")
TR = TR.sort_values("TotalRuns", ascending=False)
MW = MW.sort_values(["Wickets", "EconomyRate"], ascending=[False, True])
orange, purple = TR.iloc[0], MW.iloc[0]
hs = TR.sort_values("hs", ascending=False).iloc[0]
six = TR.sort_values("Sixes", ascending=False).iloc[0]

kpi_row([("🟠", "Orange Cap (most runs)", f"{orange.StrikerName} ({int(orange.TotalRuns)})"),
         ("🟣", "Purple Cap (most wickets)", f"{purple.BowlerName} ({int(purple.Wickets)})"),
         ("💥", "Highest score", f"{hs.StrikerName} ({int(hs.hs)})"),
         ("6️⃣", "Most sixes", f"{six.StrikerName} ({int(six.Sixes)})"),
         ("💯", "Centuries | fifties", f"{int(TB.Centuries)} | {int(TB.HalfCenturies)}"),
         ("🤝", "100-run stands", int(TB.HundredPartnership))])

takeaways([f"The Orange Cap went to <b>{orange.StrikerName}</b> ({orange.TeamName}) with <b>{int(orange.TotalRuns)}</b> runs at a strike rate of {orange.StrikeRate:.0f}; "
           f"the Purple Cap to <b>{purple.BowlerName}</b> ({purple.TeamName}) with <b>{int(purple.Wickets)}</b> wickets at {purple.EconomyRate:.2f} an over.",
           f"The event produced <b>{int(TB.Centuries)}</b> centuries, <b>{int(TB.HalfCenturies)}</b> fifties and <b>{int(TB.HundredPartnership)}</b> century stands; "
           f"the highest team innings was {int(hi_inn.runs)} by {hi_inn.team}."])


def c1():
    kb = KB.copy()
    kb["Rank"] = pd.to_numeric(kb.Rank, errors="coerce")
    kb["who"] = kb.PlayerName.fillna(kb.Partner1Name.astype(str) + " & " + kb.Partner2Name.astype(str))
    kb = kb.sort_values(["KPIs", "Rank", "KPIValues"], ascending=[True, True, False], na_position="last").groupby("KPIs").head(1)
    kw = KW.copy()
    kw["Rank"] = pd.to_numeric(kw.Rank, errors="coerce")
    kw["who"] = kw.PlayerName
    kw = kw.sort_values(["KPIs", "Rank", "KPIValues"], ascending=[True, True, False], na_position="last").groupby("KPIs").head(1)
    a = pd.concat([kb.assign(kind="Batting"), kw.assign(kind="Bowling")])
    fig = go.Figure(go.Table(header=dict(values=["", "Award", "Winner", "Team", "Value"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             cells=dict(values=[a.kind, a.KPIs, a.who, a.TeamName, a.KPIValues], align="left", height=26)))
    fig.update_layout(title="Award board (official)")
    return fig, f"{len(a)} official awards and records, each shown with its leader."


def c2():
    d = TR.head(10).sort_values("TotalRuns")
    fig = px.bar(d, x="TotalRuns", y="StrikerName", color="TeamName", color_discrete_map=TEAM_COLORS, orientation="h",
                 text=d.apply(lambda r: f"{int(r.TotalRuns)} (SR {r.StrikeRate:.0f})", axis=1))
    fig.update_layout(title="The Orange Cap race: top 10 run-scorers", xaxis_title="Runs", yaxis_title="")
    return fig, f"Only {int(d.TotalRuns.max() - d.TotalRuns.min())} runs separate first and tenth. {d.iloc[-1].StrikerName} won it by {int(d.iloc[-1].TotalRuns - d.iloc[-2].TotalRuns)}."


def c3():
    d = TR[TR.TotalRuns >= 100]
    fig = px.scatter(d, x="StrikeRate", y="TotalRuns", size=d.Sixes + 3, color="TeamName", color_discrete_map=TEAM_COLORS, hover_name="StrikerName")
    fig.update_layout(title="Runs vs strike rate (100+ runs, bubble = sixes)", xaxis_title="Strike rate", yaxis_title="Runs")
    f = d.sort_values("StrikeRate").iloc[-1]
    return fig, f"{f.StrikerName} scored fastest among the 100-run batters (SR {f.StrikeRate:.0f}); {len(d)} batters reached 100 runs."


def c4():
    d = MW.head(10).sort_values("Wickets")
    fig = px.bar(d, x="Wickets", y="BowlerName", color="TeamName", color_discrete_map=TEAM_COLORS, orientation="h",
                 text=d.apply(lambda r: f"{int(r.Wickets)} (econ {r.EconomyRate:.2f})", axis=1))
    fig.update_layout(title="The Purple Cap race: top 10 wicket-takers", xaxis_title="Wickets", yaxis_title="")
    return fig, f"{d.iloc[-1].BowlerName} took {int(d.iloc[-1].Wickets)}, {int(d.iloc[-1].Wickets - d.iloc[-2].Wickets)} more than the next bowler."


def c5():
    d = MW[(MW.LegalBallsBowled >= 60) & (MW.Wickets >= 3)]
    fig = px.scatter(d, x="EconomyRate", y="Wickets", color="TeamName", color_discrete_map=TEAM_COLORS, hover_name="BowlerName", size=d.Matches + 2)
    fig.update_layout(title="Wickets vs economy (10+ overs, 3+ wickets)", xaxis_title="Economy", yaxis_title="Wickets")
    b = d.sort_values("EconomyRate").iloc[0]
    return fig, f"Cheapest among the wicket-takers: {b.BowlerName} at {b.EconomyRate:.2f} an over for {int(b.Wickets)} wickets."


def c6():
    d = MA.groupby(["pom", "pom_team"]).size().reset_index(name="n").sort_values("n")
    fig = px.bar(d, x="n", y="pom", color="pom_team", color_discrete_map=TEAM_COLORS, orientation="h")
    fig.update_layout(title="Player of the Match awards", xaxis_title="Awards", yaxis_title="")
    t = d.groupby("pom_team").n.sum().sort_values()
    return fig, f"{len(d)} different players won an award across {len(MA)} matches; {t.index[-1]} collected the most ({int(t.iloc[-1])})."


def c7():
    d = TR.groupby("TeamName").agg(Fifties=("FiftyPlusRuns", "sum"), Centuries=("Centuries", "sum")).reset_index()
    d["tot"] = d.Fifties + d.Centuries
    d = d.sort_values("tot")
    fig = go.Figure()
    fig.add_trace(go.Bar(y=d.TeamName, x=d.Fifties, name="Fifties", orientation="h", marker_color="#2673A4"))
    fig.add_trace(go.Bar(y=d.TeamName, x=d.Centuries, name="Centuries", orientation="h", marker_color="#DE232D"))
    fig.update_layout(barmode="stack", title="50s and 100s by team", xaxis_title="Scores")
    return fig, f"{d.iloc[-1].TeamName} made the most 50+ scores ({int(d.iloc[-1].tot)}); {d.iloc[0].TeamName} the fewest ({int(d.iloc[0].tot)})."


def c8():
    ob, ow = F["agg_bat"](F["batting"]), F["agg_bowl"](F["bowling"])
    rb = dict(zip(ob.name.str.lower(), ob.runs))
    rw = dict(zip(ow.name.str.lower(), ow.wkts))
    a = TR.head(10)[["StrikerName", "TotalRuns"]].rename(columns={"StrikerName": "Player", "TotalRuns": "Official"}).assign(Metric="Runs")
    a["Ours"] = a.Player.str.lower().map(rb)
    b = MW.head(10)[["BowlerName", "Wickets"]].rename(columns={"BowlerName": "Player", "Wickets": "Official"}).assign(Metric="Wickets")
    b["Ours"] = b.Player.str.lower().map(rw)
    t = pd.concat([a, b])
    t["Check"] = np.where(t.Ours == t.Official, "Matches", "Check")
    fig = go.Figure(go.Table(header=dict(values=["Metric", "Player", "Official", "Our ball-by-ball", "Check"], fill_color="#1D2B5A", font=dict(color="white"), align="left"),
                             cells=dict(values=[t.Metric, t.Player, t.Official, t.Ours, t.Check], align="left", height=24)))
    fig.update_layout(title="Official vs our totals (top 10 run-scorers and wicket-takers)")
    ok = int((t.Check == "Matches").sum())
    return fig, f"{ok} of {len(t)} leaderboard entries match our ball-by-ball totals exactly" + ("." if ok == len(t) else "; the rest differ by a spelling or a run, see the table.")


block("1. The award board", c1, height=640)
l, r = st.columns(2)
with l:
    block("2. Orange Cap race", c2, height=420)
with r:
    block("3. Runs vs strike rate", c3, height=420)
l, r = st.columns(2)
with l:
    block("4. Purple Cap race", c4, height=420)
with r:
    block("5. Wickets vs economy", c5, height=420)
l, r = st.columns(2)
with l:
    block("6. Player of the Match", c6, height=420)
with r:
    block("7. Fifties and centuries by team", c7, height=420)
block("8. Do the official tables agree with our data?", c8, height=560)
