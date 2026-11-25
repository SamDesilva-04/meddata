"""Plotly visuals — coworker's chart library adapted for flat import structure."""
from __future__ import annotations
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import catalog
from config import BRAND as B, STATE, SERIES, RISK

GROUP_COLORS = {"Normal": SERIES[1], "Prediabetes": SERIES[3], "T2D": SERIES[0]}
CFG = {"displayModeBar": False}
_FONT = dict(family="Figtree, sans-serif", color=B["ink"], size=13)
SYMBOL = {"normal": "circle", "borderline": "triangle-up", "abnormal": "diamond", "critical": "x", "unknown": "circle-open"}

def _base(fig: go.Figure, h=300, legend=False) -> go.Figure:
    fig.update_layout(height=h, margin=dict(l=8, r=8, t=30, b=8), font=_FONT, paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", showlegend=legend,
                      hoverlabel=dict(bgcolor="#fff", font_size=13, bordercolor=B["line"]),
                      legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center"))
    fig.update_xaxes(showgrid=False, linecolor=B["line"], tickfont=dict(color=B["ink_soft"]))
    fig.update_yaxes(gridcolor="#E9F0F2", zeroline=False, tickfont=dict(color=B["ink_soft"]))
    return fig

def trend(row: dict, h=260) -> go.Figure:
    x, y = row["dates"], row["values"]
    states = [catalog.classify(v, row["biomarker"])[0] for v in y]
    fig = go.Figure()
    lo, hi = row["ref_low"], row["ref_high"]
    ymin, ymax = min(y + ([lo] if lo is not None else [])), max(y + ([hi] if hi is not None else []))
    pad = (ymax - ymin) * .25 or 1
    if lo is not None or hi is not None:
        fig.add_hrect(y0=lo if lo is not None else ymin - pad, y1=hi if hi is not None else ymax + pad,
                      fillcolor=STATE["normal"]["color"], opacity=.10, line_width=0,
                      annotation_text="Normal range", annotation_position="top left",
                      annotation_font=dict(size=11, color=STATE["normal"]["color"]))
    fig.add_trace(go.Scatter(x=x, y=y, mode="lines", line=dict(color=B["ink"], width=2, shape="spline", smoothing=.6),
                             hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(x=x, y=y, mode="markers", showlegend=False,
                             marker=dict(size=11, color=[STATE[s]["color"] for s in states],
                                         symbol=[SYMBOL[s] for s in states],
                                         line=dict(color="#fff", width=2)),
                             customdata=[STATE[s]["label"] for s in states],
                             hovertemplate="%{x|%d %b %Y}<br><b>%{y:g} " + row["unit"] + "</b> · %{customdata}<extra></extra>"))
    fig.update_yaxes(range=[ymin - pad, ymax + pad], title=row["unit"])
    fig.update_xaxes(tickformat="%b %Y")
    return _base(fig, h)

def category_radar(rows: list[dict], h=320) -> go.Figure:
    agg: dict[str, list] = {}
    for r in rows:
        agg.setdefault(r["category"], []).append(100 if r["state"] == "normal" else 60 if r["state"] == "borderline" else 20 if r["state"] == "abnormal" else 0)
    cats = [c for c in agg if len(agg[c])]
    if len(cats) < 3:
        fig = go.Figure(go.Bar(x=[catalog.CATEGORY_LABEL.get(c, c) for c in cats],
                               y=[np.mean(agg[c]) for c in cats], marker_color=SERIES[0]))
        fig.update_yaxes(range=[0, 100]); return _base(fig, h)
    th = [catalog.CATEGORY_LABEL.get(c, c) for c in cats]; r_ = [float(np.mean(agg[c])) for c in cats]
    fig = go.Figure(go.Scatterpolar(r=r_ + r_[:1], theta=th + th[:1], fill="toself",
                                    line=dict(color=SERIES[0], width=2), fillcolor="rgba(14,143,139,.18)",
                                    hovertemplate="%{theta}: %{r:.0f}/100<extra></extra>"))
    fig.update_layout(margin=dict(l=85, r=85, t=20, b=20),
                      polar=dict(radialaxis=dict(range=[0, 100], showticklabels=False, gridcolor="#E4ECEF"),
                                 angularaxis=dict(gridcolor="#E4ECEF"), bgcolor="rgba(0,0,0,0)"))
    _base(fig, h); fig.update_layout(margin=dict(l=85, r=85, t=20, b=20))
    return fig

def risk_donut(counts: dict[str, int], h=260) -> go.Figure:
    order = ["HIGH", "MEDIUM", "LOW"]
    fig = go.Figure(go.Pie(labels=order, values=[counts.get(k, 0) for k in order], hole=.66, sort=False,
                           marker=dict(colors=[RISK[k] for k in order], line=dict(color="#fff", width=3)),
                           textinfo="value", hovertemplate="%{label}: %{value} patients<extra></extra>"))
    fig.add_annotation(text=f"<b>{sum(counts.values())}</b><br>patients", showarrow=False, font=dict(size=16))
    return _base(fig, h, legend=True)

def cohort_heatmap(mat: pd.DataFrame, h=None) -> go.Figure:
    z = mat.values; labels = ["Normal", "Borderline", "Abnormal", "Critical"]
    cs = [[0, STATE["normal"]["color"]], [.33, STATE["borderline"]["color"]],
          [.66, STATE["abnormal"]["color"]], [1, STATE["critical"]["color"]]]
    text = np.where(np.isnan(z), "", np.vectorize(lambda v: labels[int(v)] if not np.isnan(v) else "")(z))
    fig = go.Figure(go.Heatmap(z=z, x=list(mat.columns), y=list(mat.index), colorscale=cs, zmin=0, zmax=3,
                               xgap=3, ygap=3, showscale=False, customdata=text,
                               hovertemplate="%{y} · %{x}<br>%{customdata}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(side="top", tickangle=-35)
    _base(fig, h or max(260, 34 * len(mat) + 140))
    fig.update_layout(margin=dict(l=8, r=8, t=110, b=8))
    return fig

def spark(values: list[float], color=B["teal"], w=90, h=26) -> str:
    if len(values) < 2: return ""
    lo, hi = min(values), max(values); rng = (hi - lo) or 1
    pts = " ".join(f"{i * (w - 6) / (len(values) - 1) + 3:.1f},{h - 4 - (v - lo) / rng * (h - 8):.1f}" for i, v in enumerate(values))
    x, y = pts.split()[-1].split(",")
    return (f"<svg width='{w}' height='{h}'><polyline points='{pts}' fill='none' stroke='{color}' stroke-width='2' "
            f"stroke-linecap='round' stroke-linejoin='round'/>"
            f"<circle cx='{x}' cy='{y}' r='3' fill='{color}'/></svg>")
