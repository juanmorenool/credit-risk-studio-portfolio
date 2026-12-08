from .i18n import select_enum, tr
import altair as alt
import streamlit as st

from ..comparison import Policy, compare, incremental
from ..model import MODELS
from .components import ACCENT, NAVY, cop, esc, graph, note, pct, result_strip, section
from .review_extensions import incremental_card, sensitivity_card


def render(apps, product):
    section(tr('03 / Decision comparison'),tr('Which policy trades off less?'),
            tr('Compare a blanket limit with a targeted limit on the same applicants and under the same stress.'))
    overview = st.container()
    with st.expander(tr('Policy controls'), expanded=False):
        left, middle, right = st.columns(3)
        model = select_enum(left,'Shared probability model',MODELS,key='compare_view-shared-probability-model')
        stress = middle.select_slider(tr('Shared stress on default odds'), [1., 1.25, 1.6, 2., 2.5, 3.],
                                      value=1.6, format_func=lambda v: f'{v:.2f}×', key='compare_view-shared-stress-on-default-odds')
        uplift = right.slider(tr('Shared LGD uplift (pp)'), 0, 35, 10, key='compare_view-shared-lgd-uplift-pp')
        left, right = st.columns(2)
        with left:
            st.markdown(tr('**A · Blanket policy**'))
            a = st.slider(tr('A: maximum base PD (%)'), 0, 100, 12, key='compare_view-a-maximum-base-pd')
            st.caption(tr('One ceiling across all applicants.'))
        with right:
            st.markdown(tr('**B · Targeted policy**'))
            b = st.slider(tr('B: general maximum base PD (%)'), 0, 100, 18, key='compare_view-b-general-maximum-base-pd')
            options = sorted(apps.segment.unique())
            preferred = options.index('High debt burden') if 'High debt burden' in options else 0
            chosen = select_enum(st,'B: segment to tighten',options,index=preferred,key='compare_view-b-segment-to-tighten')
            segment = st.slider(tr('B: segment maximum base PD (%)'), 0, 100, 12, key='compare_view-b-segment-maximum-base-pd')
            st.caption(tr('Applied cap for this segment: {v0}%. All others use {v1}%.', v0=f'{min(b, segment)}', v1=f'{b}'))
    first, second = Policy(a / 100), Policy(b / 100, chosen, min(b, segment) / 100)
    df, seg, bridge = compare(apps, model, product.lgd, stress, uplift / 100, first, second)
    x, y = (r for _, r in df.iterrows())
    delta_n = int(y.approvals - x.approvals)
    delta_loss = y.stress_loss_cop - x.stress_loss_cop
    rows, breakdown = incremental(apps, model, product.lgd, stress, uplift / 100, first, second)
    added = rows.iloc[0]
    with overview:
        result_strip(tr('Policy B vs A / summary'),
                     [(tr('Net change in approvals'), f'{delta_n:+,}'),
                      (tr('Net stress loss change'), cop(delta_loss)),
                      (tr('B-only loss-only hurdle'), pct(added.stress_loss_per_peso))],
                     tr('The hurdle covers modeled loss only for B-only approvals; it does not measure profitability.'))
    with st.container(key='compare-evidence'):
        approvals_chart, loss_chart = st.columns([1.15, 1], gap='medium')
        with approvals_chart:
            approval_card(x, y)
        with loss_chart:
            if bridge:
                loss_card(bridge)
            else:
                st.info(tr('The loss-rate bridge is undefined if either policy approves no exposure. Counts and total losses are still shown.'))
    with st.expander(tr('Approvals that change')):
        incremental_card(rows, breakdown, bridge)
    with st.expander(tr('PD sensitivity')):
        sensitivity_card(apps, model, product, stress, uplift / 100, first, second)
    with st.expander(tr('Policy detail and exports')):
        st.caption(tr('Net exposure change: {v0}', v0=cop(y.approved_ead_cop - x.approved_ead_cop)))
        metrics = [('Approval rate', pct(x.approval_rate), pct(y.approval_rate)),
                   ('Approved exposure', cop(x.approved_ead_cop), cop(y.approved_ead_cop)),
                   ('Stress expected loss', cop(x.stress_loss_cop), cop(y.stress_loss_cop)),
                   ('Stress loss / exposure', pct(x.stress_loss_rate), pct(y.stress_loss_rate))]
        for column, (label, va, vb) in zip(st.columns(4), metrics):
            column.metric(tr(label), f'B: {vb}')
            column.caption(tr('A: {v0}', v0=f'{va}'))
        detail=df.copy()
        detail['approval_rate']=detail.approval_rate.map(pct)
        detail['stress_loss_rate']=detail.stress_loss_rate.map(pct)
        st.dataframe(detail,hide_index=True,width='stretch',column_config={
            'policy':tr('Policy'),'applications':tr('Applications'),'approvals':tr('Approvals'),'approval_rate':tr('Approval rate'),
            'approved_ead_cop':st.column_config.NumberColumn(tr('Approved EAD (COP)'),format='localized'),
            'base_loss_cop':st.column_config.NumberColumn(tr('Base EL (COP)'),format='localized'),
            'stress_loss_cop':st.column_config.NumberColumn(tr('Stress EL (COP)'),format='localized'),
            'stress_loss_rate':tr('Stress EL / EAD')})
        if bridge:
            ds=lambda n: ('+' if n>=0 else '−') + cop(abs(n))
            note(tr('B vs A: {v0} approvals and {v1} stress loss. At A’s loss rate, the exposure change accounts for {v2}. The remaining {v3} is the change in expected loss per peso of exposure.', v0=f'{delta_n:+,}', v1=f'{ds(delta_loss)}', v2=f"{ds(bridge['exposure_effect_cop'])}", v3=f"{ds(bridge['loss_rate_effect_cop'])}"))
        seg = seg.assign(loss_m=seg.stress_el/1e6)
        display_segments=seg.assign(segment=seg.segment.map(tr))
        plot=alt.Chart(display_segments).mark_bar(cornerRadiusTopLeft=4,cornerRadiusTopRight=4).encode(
            x=alt.X('loss_m:Q',title=tr('Stress expected loss (COP millions)')),
            y=alt.Y('segment:N',title=None), yOffset='policy:N',
            color=alt.Color('policy:N',title=tr('Policy'),scale=alt.Scale(domain=['A','B'],range=[NAVY,ACCENT])),
            tooltip=[alt.Tooltip('policy:N',title=tr('Policy')),alt.Tooltip('segment:N',title=tr('Segment')),alt.Tooltip('approved:Q',title=tr('Approvals')),alt.Tooltip('loss_m:Q',title=tr('COP millions'),format=',.1f')])
        st.altair_chart(graph(plot,270),width='stretch',theme=None)
        st.caption(tr('Lower total loss does not imply a better policy. Pricing, economics and model uncertainty are outside this comparison.'))
        d1,d2=st.columns(2)
        d1.download_button(tr('Download policy comparison'),df.to_csv(index=False),'policy_comparison.csv','text/csv', on_click='ignore')
        d2.download_button(tr('Download comparison by segment'),seg.drop(columns='loss_m').to_csv(index=False),'comparison_by_segment.csv','text/csv', on_click='ignore')


def approval_card(a, b):
    bars = []
    names = ((a, 'A', tr('Blanket limit')), (b, 'B', tr('Targeted limit')))
    for row, letter, title in names:
        r = max(0., min(100., float(row.approval_rate)*100))
        color = ' class="muted-bar"' if letter == 'A' else ''
        bars.append(f'<div class="studio-bar"><b>{letter} · {esc(title)}</b>'
                    f'<small>{esc(pct(row.approval_rate))} ({int(row.approvals):,})</small></div>'
                    f'<div class="studio-track"><i{color} style="width:{r:.4f}%"></i></div>')
    st.markdown('<section class="studio-card">'
                f'<div class="eyebrow">{esc(tr("Approval rate"))}</div>'
                f'<h4>{esc(tr("Same {n} applicants", n=f"{int(a.applications):,}"))}</h4>'
                '<div class="studio-bar-legend"><span>0%</span><span>25%</span><span>50%</span>'
                '<span>75%</span><span>100%</span></div>'
                + ''.join(bars) + '</section>', unsafe_allow_html=True)


def loss_card(bridge):
    volume = float(bridge['symmetric_exposure_cop'])
    rate = float(bridge['symmetric_loss_rate_cop'])
    scale = abs(volume) + abs(rate)
    split = 100 * abs(volume) / scale if scale else 0.
    stack = ''
    if scale and volume*rate >= 0:
        stack = (f'<div class="studio-track studio-stack"><i style="width:{split:.4f}%"></i>'
                 f'<i class="muted-bar" style="width:{100-split:.4f}%"></i></div>')
    st.markdown('<section class="studio-card">'
                f'<div class="eyebrow">{esc(tr("Symmetric loss bridge"))}</div>'
                f'<h4>{esc(cop(bridge["net_cop"]))} · {esc(tr("Net stress loss change"))}</h4>'
                + stack +
                f'<div class="studio-bar"><span>{esc(tr("Exposure effect"))}</span><b>{esc(cop(volume))}</b></div>'
                f'<div class="studio-bar"><span>{esc(tr("Loss-rate effect"))}</span><b>{esc(cop(rate))}</b></div>'
                '</section>', unsafe_allow_html=True)
