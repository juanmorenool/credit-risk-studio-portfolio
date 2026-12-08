from .i18n import select_enum, localized_columns, tr
import altair as alt
import streamlit as st
from ..model import MODELS
from ..policy import apply_policy, by_segment, totals
from .components import ACCENT, NAVY, cop, graph, note, pct, result_strip, section


def render(apps, product):
    section(tr('02 / Prospective simulation'),tr('What would we approve?'),
        tr('Apply a policy to {v0} separate applicants. Stress their expected loss without changing who the policy accepts.', v0=f'{len(apps):,}'))
    controls, analysis = st.columns([1, 2.35], gap='medium')
    with controls, st.container(key='lab-controls'):
        st.subheader(tr('Scenario controls'), anchor=False)
        st.caption(tr('Decision rule'))
        model=select_enum(st,'Probability model',MODELS,key='approval-probability-model')
        threshold=st.slider(tr('Maximum base PD (%)'),0,100,18, key='approval-maximum-base-pd')
        target=select_enum(st,'Optional segment cap',['No segment cap']+sorted(apps.segment.unique()),key='approval-optional-segment-cap')
        cap=st.slider(tr('Segment maximum PD (%)'),min_value=0,max_value=100,value=min(12,threshold),
                     disabled=target=='No segment cap',help=tr('This can only tighten the policy. The applied cap cannot exceed the general maximum.'), key='approval-segment-maximum-pd')
        st.divider()
        st.caption(tr('Adverse scenario'))
        stress=st.select_slider(tr('Stress on default odds'),options=[1.,1.25,1.6,2.,2.5,3.],value=1.6,format_func=lambda x:f'{x:.2f}×', key='approval-stress-on-default-odds')
        uplift=st.slider(tr('Stress LGD uplift (pp)'),0,35,10, key='approval-stress-lgd-uplift-pp')
        effective_cap=min(cap,threshold)
        st.caption(tr('Base LGD {v0}. Under stress: {v1}. Approval uses base PD; stress isolates a change in credit risk, not a new decision rule.', v0=f'{product.lgd:.0%}', v1=f'{min(1, product.lgd + uplift / 100):.0%}'))
    kw=dict(model=model,base_threshold=threshold/100,lgd=product.lgd,stress_odds=stress,lgd_uplift=uplift/100)
    reference=apply_policy(apps,**kw)
    results=apply_policy(apps,**kw,targeted_segment=None if target=='No segment cap' else target,targeted_threshold=effective_cap/100)
    t=totals(results); ref=totals(reference)
    seg=by_segment(results).sort_values('stress_increment',ascending=False)
    with analysis, st.container(key='lab-results'):
        result_strip(tr('Single-policy result'),
                     [(tr('Approval rate'), pct(t['rate'])),
                      (tr('Base expected loss'), cop(t['base'])),
                      (tr('Stress expected loss'), cop(t['stress']))],
                     tr('Stress changes expected loss, not who is approved.'))
        st.caption(tr('{v0} approvals out of {v1} applications · Average base PD on approved book: {v2}', v0=f"{t['approved']:,}", v1=f"{t['total']:,}", v2=f"{(pct(t['avg_pd']) if t['approved'] else '—')}"))
        if target!='No segment cap':
            note(tr('Compared with the same policy without the segment cap: {v0} fewer approvals and {v1} less stress loss. Applied cap: {v2}%.', v0=f"{ref['approved'] - t['approved']:,}", v1=f"{cop(ref['stress'] - t['stress'])}", v2=f'{effective_cap}'))
        st.subheader(tr('Loss by segment'), anchor=False)
        series=seg.melt(id_vars='segment',value_vars=['base_el','stress_el'],var_name='case',value_name='loss')
        series['case']=series.case.map({'base_el':tr('Base'),'stress_el':tr('Stress')})
        series['segment']=series.segment.map(tr)
        series['loss_m']=series.loss/1e6
        plot=alt.Chart(series).mark_bar(cornerRadiusTopLeft=4,cornerRadiusTopRight=4).encode(
            y=alt.Y('segment:N',title=None,sort=[tr(x) for x in seg.segment]),yOffset='case:N',
            x=alt.X('loss_m:Q',title=tr('Expected loss (COP millions)')),
            color=alt.Color('case:N',title=None,scale=alt.Scale(domain=[tr('Base'),tr('Stress')],range=[NAVY,ACCENT])),
            tooltip=[alt.Tooltip('segment:N',title=tr('Segment')),alt.Tooltip('case:N',title=tr('Scenario')),alt.Tooltip('loss_m:Q',title=tr('COP millions'),format=',.1f')])
        st.altair_chart(graph(plot,245),width='stretch',theme=None)
        delta=t['stress']-t['base']
        if delta>0 and len(seg):
            top=seg.iloc[0]
            note(tr('Stress adds {v0} in expected loss. {v1} contributes {v2} of that increase.', v0=f'{cop(delta)}', v1=tr(top.segment), v2=f'{top.stress_increment / delta:.0%}'))
    with analysis, st.expander(tr('Segment breakdown and formula')):
        for metric,label,val in zip(st.columns(2),('Approval rate','Approved EAD'),(pct(t['rate']),cop(t['ead']))):
            metric.metric(tr(label),val)
        display = seg.assign(approval_rate=seg.approval_rate.map(pct))
        labels = {'segment':'Segment','applications':'Applications','approved':'Approvals',
                  'approved_ead':'Approved EAD (COP)','base_el':'Base EL (COP)','stress_el':'Stress EL (COP)',
                  'approval_rate':'Approval rate','stress_increment':'Stress increment (COP)'}
        st.dataframe(localized_columns(display,labels,values=('segment',)),hide_index=True,width='stretch')
        st.markdown(tr('**Expected loss = Σ (PD × LGD × EAD)** across accepted applicants. Stress multiplies PD **odds**, not PD itself. Term-loan EAD uses origination principal as a conservative proxy; cards add a share of the undrawn line. This is not accounting ECL.'))
    analysis.download_button(tr('Download policy results'),results.to_csv(index=False),'policy_results.csv','text/csv', on_click='ignore')
