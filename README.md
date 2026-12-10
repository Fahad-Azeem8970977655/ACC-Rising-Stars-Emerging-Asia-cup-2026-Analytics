# Asia Cup Rising Stars 2026 dashboard

An interactive Streamlit dashboard for the DP World Men's Asia Cup Rising Stars 2026
(8 teams, 15 matches, 50 overs, Doha). Built from `data/ACC_Rising_Stars_2026_Full.xlsx`;
the ball-by-ball `ACC_*` sheets are the source of truth.

## Run it
```
pip install -r requirements.txt
streamlit run app.py
```

## Pages (37)
| # | Page | File |
|---|------|------|
| 0 | Overview | `views/0_Overview.py` |
| 1 | Batting Lab | `views/1_Batting_Lab.py` |
| 2 | Bowling Lab | `views/2_Bowling_Lab.py` |
| 3 | Phases and Pressure | `views/3_Phases_and_Pressure.py` |
| 4 | Shot Map | `views/4_Shot_Map.py` |
| 5 | Partnerships and Fielding | `views/5_Partnerships_and_Fielding.py` |
| 6 | Matchups and Players | `views/6_Matchups_and_Players.py` |
| 7 | Match Centre | `views/7_Match_Centre.py` |
| 8 | Match Turning Points | `views/8_Match_Turning_Points.py` |
| 9 | Clutch and Pressure | `views/9_Clutch_and_Pressure.py` |
| 10 | Bowler Accuracy | `views/10_Bowler_Accuracy.py` |
| 11 | Data Quality | `views/11_Data_Quality.py` |
| 12 | What If Calculator | `views/12_What_If_Calculator.py` |
| 13 | Scouting Report | `views/13_Scouting_Report.py` |
| 14 | Player Impact | `views/14_Player_Impact.py` |
| 15 | Captaincy | `views/15_Captaincy.py` |
| 16 | True Table | `views/16_True_Table.py` |
| 17 | NRR Simulator | `views/17_NRR_Simulator.py` |
| 18 | Ground and Timing | `views/18_Ground_and_Timing.py` |
| 19 | Styles and Roles | `views/19_Styles_and_Roles.py` |
| 20 | Compare Teams | `views/20_Compare_Teams.py` |
| 21 | Finishing and Flow | `views/21_Finishing_and_Flow.py` |
| 22 | Synergy and Extras | `views/22_Synergy_and_Extras.py` |
| 23 | Field Placement | `views/23_Field_Placement.py` |
| 24 | Expected Runs | `views/24_Expected_Runs.py` |
| 25 | Captains and Leadership | `views/25_Captains_and_Leadership.py` |
| 26 | Official Leaderboards | `views/26_Official_Leaderboards.py` |
| 27 | Squad Explorer | `views/27_Squad_Explorer.py` |
| 28 | Knockout Story | `views/28_Knockout_Story.py` |
| 29 | Officials and Conditions | `views/29_Officials_and_Conditions.py` |
| 30 | Over by Over Explorer | `views/30_Over_by_Over_Explorer.py` |
| 31 | Head to Head Matrix | `views/31_Head_to_Head_Matrix.py` |
| 32 | Batter Survival | `views/32_Batter_Survival.py` |
| 33 | Rhythm and Streaks | `views/33_Rhythm_and_Streaks.py` |
| 34 | Bowling Duos | `views/34_Bowling_Duos.py` |
| 35 | Par and Projection Lab | `views/35_Par_and_Projection_Lab.py` |
| 36 | Power Rankings | `views/36_Power_Rankings.py` |

## Structure
```
app.py                 entry point and sidebar navigation
views/                 one file per page
utils/data.py          reads the workbook, cleans names, builds the joined tables (no Streamlit)
utils/common.py        theme CSS, page header, KPI cards, takeaways, chart blocks
utils/*.py             models: winprob, impact, xruns, truetable, nrr, captain, field, clustering
assets/                tournament logo
.streamlit/config.toml colours taken from the logo
data/                  the workbook
```

## Notes
- Every chart is built by `block(title, builder)`, which also writes its one-line insight from the data.
  A chart that cannot be built shows a soft message; set `RS_DEBUG=1` to see the error instead.
- The sidebar stage filter (Group A, Group B, Semi-Final, Final) applies to most pages. Pages that need
  the whole event (True Table, NRR Simulator) say so at the top.
- Each ground always started at the same time (UDST 09:00, West End 13:00), so ground and start time cannot be separated.
- Data checks against Cricbuzz are on the Data Quality page.
- The workbook's `ACC_Manhattan` and `ACC_ManhattanWickets` sheets list every row twice; the Over-by-Over Explorer drops the duplicates.
- ACC's own head-to-head sheet counts wides and byes as runs, so the Head-to-Head Matrix is built from the ball-by-ball table instead.
- Pages 25-31 (Captains, Official Leaderboards, Squad Explorer, Knockout Story, Officials, Over-by-Over, Head-to-Head) were added after the first release.

## Analyses you will not find on a scorecard site (pages 32-36)
- **Batter Survival & Danger Zones:** survival curves, dismissal risk per 100 balls by ball of the innings, phase, pace vs spin, and how long partnerships live.
- **Rhythm & Streaks:** ball-of-the-over patterns, and tests of the "hot hand", boundary streaks, over-to-over momentum and bowler bounce-back against what chance
  (given the batter and the phase) would produce. The raw hot-hand gap disappears once context is allowed for.
- **Bowling Duos:** the pairs that worked the two ends together, with a warning about selection (a bowler who is hit is taken off).
- **Par & Projection Lab:** par by over, ahead/behind-par heatmap, how wrong a run-rate projection is, and when the total is decided.
- **Power Rankings:** margin-of-victory Elo, strength of schedule, and win chances if any two teams met tomorrow.
- The feed's commentary is plain results text (no dropped catches or reviews) and the players table has no ages, so those analyses are not offered.
