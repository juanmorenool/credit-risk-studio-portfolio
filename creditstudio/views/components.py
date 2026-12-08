"""Display-only styles, summaries and formatting for the Studio."""
import html
from pathlib import Path

import numpy as np
import streamlit as st

from .i18n import tr

ACCENT = '#c6ec97'
NAVY = '#89afa4'
GRID = '#45554d'
CHART_TEXT = '#d4e3d8'


def cop(amount, digits=1):
    x = float(amount)
    if abs(x) >= 1e9:
        return tr('COP {amount}bn', amount=f'{x/1e9:,.{digits}f}')
    if abs(x) >= 1e6:
        return tr('COP {amount}m', amount=f'{x/1e6:,.{digits}f}')
    return f'COP {x:,.0f}'


def pct(value):
    return '—' if value is None or not np.isfinite(value) else f'{value:.1%}'


def esc(value):
    return html.escape(str(value), quote=True)


def section(num, title, subtitle):
    if num[:2].isdigit():
        with st.container(key='studio-section'):
            st.markdown(f'<div class="eyebrow">{esc(num)}</div>', unsafe_allow_html=True)
            st.subheader(title, anchor=False)
            st.caption(subtitle)
    else:
        st.subheader(title, anchor=False)
        st.caption(subtitle)


def note(text):
    st.markdown(f'<div class="insight">{esc(text)}</div>', unsafe_allow_html=True)


def graph(chart, height=315):
    return (chart.properties(height=height)
            .configure(background='transparent', font='IBM Plex Sans')
            .configure_view(strokeWidth=0)
            .configure_axis(labelColor=CHART_TEXT, titleColor=CHART_TEXT, gridColor=GRID,
                            domainColor=GRID, tickColor=GRID, labelFontSize=11)
            .configure_legend(labelColor=CHART_TEXT, titleColor=CHART_TEXT, orient='bottom'))


def apply_style():
    st.html(Path(__file__).with_name('terminal.css'))


def result_strip(kicker, metrics, footer=None):
    """Lead with three results without changing their underlying measurements."""
    entries = ''.join(f'<div class="strip-metric"><strong>{esc(value)}</strong>'
                      f'<span>{esc(label)}</span></div>' for label, value in metrics)
    foot = f'<p class="strip-foot">{esc(footer)}</p>' if footer else ''
    st.markdown(f'<section class="studio-strip"><div class="eyebrow">{esc(kicker)}</div>'
                f'<div class="strip-metrics">{entries}</div>{foot}</section>', unsafe_allow_html=True)
