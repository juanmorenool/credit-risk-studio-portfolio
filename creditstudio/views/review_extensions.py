"""Review cards used by the main policy comparison view."""
from .i18n import localized_columns, tr
import altair as alt
import pandas as pd
import streamlit as st

from ..calibration import sensitivity
from .components import ACCENT, NAVY, cop, graph, note, pct, section


def incremental_card(rows, breakdown, bridge):
    section(tr('WHO CHANGES DECISION'),tr('Incremental approvals'),
        tr('Only B approves the B-only group; only A approves the A-only group. Both are reported if the policies cross.'))
    added = rows.iloc[0]
    c1,c2,c3,c4 = st.columns(4)
    c1.metric(tr('B-only approvals'), f'{int(added.applications):,}')
    c2.metric(tr('B-only exposure'), cop(added.exposure_cop))
    c3.metric(tr('B-only average base PD'), pct(added.average_base_pd))
    c4.metric(tr('B-only loss-only hurdle'), pct(added.stress_loss_per_peso))
    if added.applications:
        note(tr('{v0} of the B-only exposure would cover {v1} of modeled adverse loss alone. It excludes funding, operating costs and timing; it is not a profitability claim.', v0=f'{pct(added.stress_loss_per_peso)}', v1=f'{cop(added.stress_loss_cop)}'))
    if int(rows.iloc[1].applications):
        st.info(tr('{v0} applicants are also A-only. Net policy changes are the two groups’ differences, not the B-only total.', v0=f'{int(rows.iloc[1].applications):,}'))
    with st.expander(tr('Switching groups and segments')):
        display = rows.assign(
            average_base_pd=rows.average_base_pd.map(pct),
            stress_loss_per_peso=rows.stress_loss_per_peso.map(pct))
        labels={'change':'Change','segment':'Segment','applications':'Applications','exposure_cop':'Exposure (COP)',
                'base_loss_cop':'Base EL (COP)','stress_loss_cop':'Stress EL (COP)',
                'average_base_pd':'Average base PD','stress_loss_per_peso':'Adverse loss per peso'}
        st.dataframe(localized_columns(display,labels,values=('change',)),hide_index=True,width='stretch')
        if not breakdown.empty:
            st.dataframe(localized_columns(breakdown,labels,values=('change','segment')),hide_index=True,width='stretch')
        st.download_button(tr('Download incremental summary'),rows.to_csv(index=False),'incremental_approvals.csv','text/csv')
        st.download_button(tr('Download incremental by segment'),breakdown.to_csv(index=False),'incremental_by_segment.csv','text/csv')
    if bridge:
        with st.expander(tr('Loss bridge: A, B and symmetric references')):
            chart=pd.DataFrame([
                ('A reference',bridge['exposure_effect_cop'],bridge['loss_rate_effect_cop']),
                ('B reference',bridge['b_reference_exposure_cop'],bridge['b_reference_loss_rate_cop']),
                ('Symmetric average',bridge['symmetric_exposure_cop'],bridge['symmetric_loss_rate_cop'])],
                columns=['Reference','Exposure (COP)','Loss rate (COP)'])
            st.dataframe(localized_columns(chart.assign(**{'Net change (COP)':bridge['net_cop']}),values=('Reference',)),hide_index=True,width='stretch')
            st.caption(tr('Every row reconciles to the same total (B minus A). The symmetric bridge averages the two orderings and is still descriptive, not causal.'))


def sensitivity_card(apps, model, product, stress, uplift, first, second):
    section(tr('IF PD IS TOO LOW'),tr('PD sensitivity, not refitting'),
        tr('Apply an assumed uplift to base PD odds, re-run both approval rules, then apply the separate adverse scenario.'))
    selected = st.select_slider(tr('Assumed base PD odds uplift'), options=[1.,1.10,1.25,1.50,2.],
                               value=1.25,format_func=lambda x:f'{x:.2f}×',key='base-pd-uplift')
    table = sensitivity(apps, model, product.lgd, stress, uplift, first, second)
    raw = table[table.pd_odds_multiplier.eq(1)].set_index('policy')
    now = table[table.pd_odds_multiplier.eq(selected)].set_index('policy')
    cols=st.columns(2)
    for c,k in zip(cols,'AB'):
        c.metric(tr('Policy {v0} approvals at {v1}×', v0=f'{k}', v1=f'{selected:.2f}'),f'{int(now.loc[k,"approvals"]):,}',
                 delta=tr('{delta} vs 1.00×',delta=f'{int(now.loc[k,"approvals"]-raw.loc[k,"approvals"]):+,}'),delta_color='off')
        c.caption(tr('Re-selected book: {v0} under stress. Original approvals revalued: {v1}.', v0=f"{cop(now.loc[k, 'stress_loss_cop'])}", v1=f"{cop(now.loc[k, 'fixed_book_stress_loss_cop'])}"))
    plot=alt.Chart(table).mark_line(point=True).encode(
        x=alt.X('pd_odds_multiplier:Q',title=tr('Assumed multiplier on base PD odds')),
        y=alt.Y('approvals:Q',title=tr('Applications approved')),
        color=alt.Color('policy:N',title=tr('Policy'),scale=alt.Scale(domain=['A','B'],range=[NAVY,ACCENT])),
        tooltip=[alt.Tooltip('policy:N',title=tr('Policy')),alt.Tooltip('pd_odds_multiplier:Q',title=tr('Assumed multiplier on base PD odds')),alt.Tooltip('approvals:Q',title=tr('Approvals'))])
    st.altair_chart(graph(plot,225),width='stretch',theme=None)
    st.caption(tr('Illustrative grid, not estimated from held-out outcomes or generated recent cohorts. Re-selection and fixed-book revaluation answer different questions. No held-out labels are used to change the original test results.'))
    st.download_button(tr('Download PD sensitivity'),table.to_csv(index=False),'pd_sensitivity.csv','text/csv')
