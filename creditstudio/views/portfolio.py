from .i18n import tr
import altair as alt
import streamlit as st
from ..data import cohort_matrix, historical_summary
from .components import graph, note, pct, result_strip, section


def render(hist, cutoff):
    section(tr('01 / Historical monitoring'),tr('Where did delinquency build?'),
        tr('Read cumulative 90+ days past due (DPD) by origination cohort and months on book (MOB).'))
    summary=historical_summary(hist,cutoff)
    result_strip(tr('Portfolio / 12 months'),
                 [(tr('Observed 12m default'), pct(summary['observed_rate'])),
                  (tr('12-month mature'), f'{summary["eligible"]:,}'),
                  (tr('Historical loans'), f'{summary["all"]:,}')],
                 tr('The 12-month rate excludes immature loans.'))
    window=st.slider(tr('Trailing origination window (months)'),12,48,24,step=6, key='portfolio-trailing-origination-window-months')
    matrix=cohort_matrix(hist,cutoff,months_back=window)
    if not matrix.empty:
        st.subheader(tr('Cumulative delinquency by cohort'),anchor=False)
        at_mob=matrix[matrix.mob.eq(6)]
        if len(at_mob)>=2:
            latest=at_mob.iloc[-1]; first=at_mob.iloc[max(0,len(at_mob)-7)]
            note(tr('At six months on book, the {v0} cohort reached {v1} versus {v2} for {v3}. The comparison uses the same loan age.', v0=f'{latest.cohort}', v1=f'{latest.rate:.1%}', v2=f'{first.rate:.1%}', v3=f'{first.cohort}'))
        chart=alt.Chart(matrix).mark_rect(cornerRadius=2).encode(
            x=alt.X('mob:O',title=tr('Months on book'),sort=list(range(1,13))),
            y=alt.Y('cohort:O',title=tr('Origination month'),sort='descending'),
            color=alt.Color('rate:Q',title=tr('Ever 90+ DPD'),scale=alt.Scale(range=['#40594c','#83a574','#c6ec97']),legend=alt.Legend(format='.0%')),
            tooltip=[alt.Tooltip('cohort:O',title=tr('Cohort')),alt.Tooltip('mob:O',title=tr('MOB')),alt.Tooltip('n:Q',title=tr('Loans'),format=','),
            alt.Tooltip('defaults:Q',title=tr('Defaults'),format=','),alt.Tooltip('rate:Q',title=tr('Ever 90+ DPD'),format='.1%')])
        st.altair_chart(graph(chart,max(250,15*matrix.cohort.nunique())),width='stretch',theme=None)
        st.caption(tr('Blank cells indicate unobserved months, not zero delinquency. Each cell uses the original cohort count as denominator.'))
        st.download_button(tr('Download cohort metrics'),matrix.to_csv(index=False),'cohort_metrics.csv','text/csv')
    else:
        st.info(tr('No observed cohorts in this window.'))

    with st.expander(tr('Portfolio figures and definitions')):
        for c,(label,val) in zip(st.columns(4), [('Historical loans',f'{summary["all"]:,}'),
                ('12-month mature',f'{summary["eligible"]:,}'),('Observed 12m default',pct(summary['observed_rate'])),
                ('Recent originations',f'{summary["recent"]:,}')]):
            c.metric(tr(label),val)
        st.caption(tr('Recent = last six observed origination months. The 12-month rate excludes immature loans.'))
