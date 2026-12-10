import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from utils.common import kpi_row, page_setup, block, takeaways, short, TEAM_COLORS, PHASE_COLORS, GROUP_COLORS

D = page_setup("Batter Survival & Danger Zones", "⏳", "How long does a batter last, when is he most at risk, and what does each extra ball cost the bowling side?")
B, BT, PA = D["balls"], D["batting"], D["partnerships"]
st.caption("Survival curves use every batting innings (any way of getting out). The risk-per-100-balls charts count dismissals credited to a bowler, so run-outs are left out. "
           "Cells with fewer than 100 balls are not drawn.")

BANDS = [0, 5, 10, 20, 30, 45, 10 ** 4]
BL = ["1-5", "6-10", "11-20", "21-30", "31-45", "46+"]
bf = B[B.ball_faced == 1].copy()
bf["k"] = bf.groupby(["match_id", "innings", "batter_id"]).cumcount() + 1          # which ball of his innings this is
bf["dis"] = bf.bowler_wicket.fillna(0).astype(int)
bf["band"] = pd.cut(bf.k, BANDS, labels=BL)
inn = BT[BT.balls > 0].copy()
inn["out"] = inn["out"].astype(bool)


def km(dur, ev, tmax=60, min_risk=8):
    dur, ev = np.asarray(dur), np.asarray(ev).astype(bool)
    xs, ys, s = [0], [1.0], 1.0
    for t in range(1, tmax + 1):
        risk = int((dur >= t).sum())
        if risk < min_risk:
            break
        s *= 1 - ((dur == t) & ev).sum() / risk
        xs.append(t)
        ys.append(s)
    return np.array(xs), np.array(ys)


def median_t(xs, ys):
    hit = xs[ys <= 0.5]
    return int(hit[0]) if len(hit) else None


def hz(d):
    return d.dis.sum() / max(len(d), 1) * 100


early, late = bf[bf.k <= 10], bf[bf.k > 20]
xs_all, ys_all = km(inn.balls, inn.out)
med = median_t(xs_all, ys_all)
kpi_row([("🏏", "Batter innings", f"{len(inn):,}"), ("☝️", "Dismissals", int(inn.out.sum())),
         ("⏳", "Median survival", f"{med} balls" if med else f"over {xs_all.max()} balls"),
         ("⚠️", "Risk in balls 1-10", f"{hz(early):.1f} per 100"), ("🛡️", "Risk after ball 20", f"{hz(late):.1f} per 100")])

takeaways([f"A batter's first ten balls carried <b>{hz(early):.1f}</b> dismissals per 100 balls against <b>{hz(late):.1f}</b> once he had faced more than 20: "
           + (f"he was about {hz(early) / hz(late):.1f} times as likely to get out early." if hz(late) > 0 and hz(early) > hz(late) else "the risk did not fall as the innings went on."),
           f"Half of all innings were over within <b>{med}</b> balls." if med else "More than half of all innings lasted beyond the plotted range."])


def c1():
    grp = {"Top order (1-3)": inn[inn.batting_pos <= 3], "Middle (4-7)": inn[(inn.batting_pos >= 4) & (inn.batting_pos <= 7)],
           "Lower (8-11)": inn[inn.batting_pos >= 8], "Everyone": inn}
    cols = {"Top order (1-3)": "#DE232D", "Middle (4-7)": "#2673A4", "Lower (8-11)": "#F78225", "Everyone": "#1D2B5A"}
    fig = go.Figure()
    meds = []
    for name, d in grp.items():
        if len(d) < 10:
            continue
        x, y = km(d.balls, d.out)
        fig.add_trace(go.Scatter(x=x, y=y * 100, mode="lines", name=f"{name} ({len(d)})", line=dict(color=cols[name], width=4 if name == "Everyone" else 2, shape="hv")))
        meds.append((name, median_t(x, y)))
    fig.add_hline(y=50, line_dash="dot")
    fig.update_layout(title="How long does a batter survive? (chance of still being in)", xaxis_title="Balls faced", yaxis_title="Still batting (%)", yaxis_range=[0, 102])
    s = {k: np.interp(10, *km(d.balls, d.out)) * 100 for k, d in grp.items() if len(d) >= 10}
    return fig, ("Chance of still being in after 10 balls: " + ", ".join(f"{k.split(' (')[0].lower()} {v:.0f}%" for k, v in s.items() if k != "Everyone")
                 + f". Overall {s.get('Everyone', 0):.0f}% survive 10 balls and {np.interp(20, xs_all, ys_all) * 100:.0f}% survive 20.")


def c2():
    g = bf.groupby("band", observed=True).agg(balls=("k", "size"), d=("dis", "sum")).reset_index()
    g["hz"] = g.d / g.balls * 100
    fig = px.bar(g, x="band", y="hz", text=g.apply(lambda r: f"{r.hz:.1f} ({int(r.d)} in {int(r.balls)})", axis=1), color_discrete_sequence=["#DE232D"])
    fig.update_layout(title="Danger zone: dismissals per 100 balls, by ball of the innings", xaxis_title="Ball of the batter's innings", yaxis_title="Dismissals per 100 balls")
    top = g.sort_values("hz").iloc[-1]
    return fig, f"The most dangerous stretch was balls {top.band}: {top.hz:.1f} dismissals per 100 balls ({int(top.d)} of the {int(g.d.sum())} bowler-credited dismissals)."


def c3():
    d = bf.dropna(subset=["bowler_group"])
    g = d.groupby(["band", "bowler_group"], observed=True).agg(balls=("k", "size"), dd=("dis", "sum")).reset_index()
    g = g[g.balls >= 100]
    g["hz"] = g.dd / g.balls * 100
    fig = px.bar(g, x="band", y="hz", color="bowler_group", barmode="group", color_discrete_map=GROUP_COLORS,
                 text=g.hz.map(lambda v: f"{v:.1f}"))
    fig.update_layout(title="Risk against pace and spin as the innings goes on", xaxis_title="Ball of the batter's innings", yaxis_title="Dismissals per 100 balls")
    tot = d.groupby("bowler_group").apply(lambda x: hz(x))
    return fig, "Overall risk per 100 balls: " + ", ".join(f"{k} {v:.1f}" for k, v in tot.items()) + ". Spin's edge or deficit by band is in the bars; thin cells are left out."


def c4():
    g = bf.groupby(["phase", "band"], observed=True).agg(balls=("k", "size"), dd=("dis", "sum")).reset_index()
    g = g[g.balls >= 100]
    g["hz"] = g.dd / g.balls * 100
    pv = g.pivot(index="band", columns="phase", values="hz").reindex(index=BL, columns=["Powerplay", "Middle", "Death"])
    fig = go.Figure(go.Heatmap(z=pv.values, x=pv.columns, y=pv.index, colorscale="YlOrRd", text=np.round(pv.values, 1), texttemplate="%{text}", colorbar=dict(title="Per 100")))
    fig.update_layout(title="Risk per 100 balls: stage of the innings vs phase of the match", xaxis_title="Phase of the match", yaxis_title="Ball of the batter's innings", yaxis_autorange="reversed")
    flat = g.sort_values("hz")
    return fig, (f"Riskiest cell: balls {flat.iloc[-1].band} in the {flat.iloc[-1].phase} ({flat.iloc[-1].hz:.1f} per 100). "
                 f"Safest: balls {flat.iloc[0].band} in the {flat.iloc[0].phase} ({flat.iloc[0].hz:.1f}).")


def c5():
    g = bf.groupby("band", observed=True).agg(balls=("k", "size"), d=("dis", "sum"), r=("batter_runs", "sum")).reset_index()
    g["hz"], g["sr"] = g.d / g.balls * 100, g.r / g.balls * 100
    fig = px.scatter(g, x="hz", y="sr", text="band", size=g.balls, color_discrete_sequence=["#1D2B5A"])
    fig.update_traces(textposition="top center", mode="lines+markers+text")
    fig.update_layout(title="The price of runs: strike rate against risk, by ball of the innings", xaxis_title="Dismissals per 100 balls", yaxis_title="Strike rate")
    a, z = g.iloc[0], g.iloc[-1]
    return fig, f"Balls {a.band}: strike rate {a.sr:.0f} at {a.hz:.1f} dismissals per 100. Balls {z.band}: strike rate {z.sr:.0f} at {z.hz:.1f}."


def c6():
    d = bf[bf.dis == 1].dropna(subset=["wicket_type"])
    g = d.groupby(["band", "wicket_type"], observed=True).size().reset_index(name="n")
    fig = px.bar(g, x="band", y="n", color="wicket_type", barnorm="percent", color_discrete_sequence=["#2673A4", "#DE232D", "#F78225", "#3E9B4F", "#5B2C83", "#868E96"])
    fig.update_layout(title="How batters get out, by ball of the innings (100% bars)", xaxis_title="Ball of the batter's innings", yaxis_title="Share of dismissals (%)")
    e, l = d[d.k <= 10], d[d.k > 20]
    cs = lambda x: (x.wicket_type.str.contains("Caught")).mean() * 100
    return fig, f"{len(e)} dismissals came in the first 10 balls and {len(l)} after ball 20; caught dismissals made up {cs(e):.0f}% of the first group and {cs(l):.0f}% of the second."


def c7():
    g = inn.groupby(["name", "team"]).agg(inns=("runs", "size"), med=("runs", "median"), avg=("runs", "mean"), mx=("runs", "max"),
                                           s20=("runs", lambda s: (s >= 20).mean() * 100)).reset_index()
    g = g[g.inns >= 4]
    if len(g) < 6:
        raise ValueError("too few batters")
    fig = px.scatter(g, x="s20", y="med", size=g.inns * 3, color="team", color_discrete_map=TEAM_COLORS, hover_name="name",
                     text=g.apply(lambda r: r["name"] if (r.s20 >= g.s20.quantile(0.85) or r.med >= g.med.quantile(0.9)) else "", axis=1))
    fig.update_traces(textposition="top center")
    fig.update_layout(title="Reliability map (4+ innings): how often a batter reaches 20, and his typical score", xaxis_title="Innings reaching 20 or more (%)", yaxis_title="Median score")
    t = g.sort_values(["s20", "med"], ascending=False).iloc[0]
    return fig, f"{len(g)} batters played 4+ innings. Most reliable starter: {t['name']} ({t.s20:.0f}% of innings reached 20, median {t.med:.0f}). Median score across these batters: {g.med.median():.0f}."


def c8():
    d = PA[PA.balls > 0].copy()
    d["ended"] = d.broken.astype(bool)
    x, y = km(d.balls, d.ended, tmax=80, min_risk=6)
    fig = go.Figure(go.Scatter(x=x, y=y * 100, mode="lines", line=dict(color="#2673A4", width=3, shape="hv")))
    fig.add_hline(y=50, line_dash="dot")
    fig.update_layout(title="How long do partnerships last? (chance a stand is still alive)", xaxis_title="Balls faced together", yaxis_title="Stand still alive (%)", yaxis_range=[0, 102])
    m = median_t(x, y)
    early = d[d.balls <= 12]
    return fig, (f"{len(d)} partnerships: half were over within {m if m else x.max()} balls; {np.interp(12, x, y) * 100:.0f}% survived 12 balls and "
                 f"{np.interp(30, x, y) * 100:.0f}% survived 30. {int((early.ended).sum())} stands ended inside 12 balls.")


block("1. Survival curves", c1, height=420)
l, r = st.columns(2)
with l:
    block("2. The danger zone", c2, height=400)
with r:
    block("3. Pace and spin as an innings ages", c3, height=400)
l, r = st.columns(2)
with l:
    block("4. Phase of the match vs stage of the innings", c4, height=400)
with r:
    block("5. The price of runs", c5, height=400)
l, r = st.columns(2)
with l:
    block("6. How batters get out as they settle", c6, height=400)
with r:
    block("7. The reliability map", c7, height=400)
block("8. Partnership survival", c8, height=400)
