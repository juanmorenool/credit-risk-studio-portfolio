from .i18n import tr
import altair as alt
import numpy as np
import pandas as pd
import streamlit as st
from ..model import MODELS, calibration_points
from ..calibration import diagnostics
from .components import ACCENT, NAVY, graph, note, pct, result_strip, section


def render(metrics, points, splits):
    section(tr('04 / Model evidence'),tr('Which model earns its place?'),
        tr('Train, calibrate and test in sequential windows, with a 12-month gap for outcomes to mature.'))
    cal = float(splits.loc[splits.Window.eq('Calibration'), 'Observed default rate'].iloc[0])
    diag = diagnostics(points, cal)
    base_diag = diag[diag.model.eq(MODELS[0])].iloc[0]
    gap = float(base_diag.observed_minus_predicted)
    result_strip(tr('Calibration on test'),
                 [(tr('Observed rate minus logistic PD'), f'{gap*100:+.1f} pp'),
                  (tr('Test actual'), pct(base_diag.test_observed)),
                  (tr('Test mean PD'), pct(base_diag.test_mean_pd))],
                 tr('This gap is a diagnostic, not an adjustment to individual PDs.'))
    st.subheader(tr('Calibration by decile'),anchor=False)
    p=calibration_points(points)
    p['model']=p.model.map(tr)
    hi=min(1.,max(.25,np.ceil((max(p.predicted.max(),p.observed.max())+.02)*10)/10))
    axis=alt.Scale(domain=[0,hi])
    base=alt.Chart(pd.DataFrame({'x':[0,hi],'y':[0,hi]})).mark_line(strokeDash=[5,4],color='#b5c9bf').encode(x='x:Q',y='y:Q')
    c=alt.Chart(p).mark_line(point=True).encode(x=alt.X('predicted:Q',title=tr('Mean predicted PD'),axis=alt.Axis(format='%'),scale=axis),
        y=alt.Y('observed:Q',title=tr('Observed rate'),axis=alt.Axis(format='%'),scale=axis),
        color=alt.Color('model:N',title=None,scale=alt.Scale(domain=[tr(m) for m in MODELS],range=[ACCENT,NAVY])),
        order='bin:Q',tooltip=[alt.Tooltip('model:N',title=tr('Model')),alt.Tooltip('predicted:Q',title=tr('Mean predicted PD'),format='.1%'),alt.Tooltip('observed:Q',title=tr('Observed rate'),format='.1%'),alt.Tooltip('n:Q',title=tr('Observations'))])
    st.altair_chart(graph(base+c,265),width='stretch',theme=None)
    st.caption(tr('Points split each test sample into ten equally sized score groups. Calibration is fitted before the test window. Lower Brier is better.'))
    st.subheader(tr('Calibration is a decision risk'),anchor=False)
    note(tr('Observed default rose from {v0} in calibration to {v1} on test. The logistic mean PD on test was {v2}. This gap is diagnostic; it does not justify adding the same percentage points to every applicant.', v0=f'{pct(cal)}', v1=f'{pct(base_diag.test_observed)}', v2=f'{pct(base_diag.test_mean_pd)}'))
    with st.expander(tr('Model evidence tables')):
        st.dataframe(splits.assign(Window=splits.Window.map(tr)),hide_index=True,width='stretch',column_config={
            **{c:tr(c) for c in ('Window','First cohort','Last cohort','Loans')},
            'Observed default rate':st.column_config.NumberColumn(tr('Observed default rate'),format='percent')})
        view = diag.assign(model=diag.model.map(tr))
        for col in ['calibration_observed','test_observed','test_mean_pd']:
            view[col]=view[col].map(pct)
        view['observed_minus_predicted']=view.observed_minus_predicted.map(lambda x:f'{100*x:+.2f} pp')
        st.dataframe(view,hide_index=True,width='stretch',column_config={
            'model':tr('Model'),'calibration_observed':tr('Calibration actual'),'test_observed':tr('Test actual'),
            'test_mean_pd':tr('Test mean PD'),'observed_minus_predicted':tr('Test actual − PD'),
            'calibration_in_large_log_odds':st.column_config.NumberColumn(tr('Intercept (slope fixed at 1)'),format='%.3f'),
            'calibration_slope':st.column_config.NumberColumn(tr('Free slope'),format='%.3f')})
        st.caption(tr('A positive intercept signals underprediction in aggregate. A slope of one is ideal; a slope below one suggests overly spread predictions. Held-out diagnostics are never applied to the fitted models.'))
        st.subheader(tr('Out-of-time results'),anchor=False)
        st.dataframe(metrics.assign(Model=metrics.Model.map(tr)),hide_index=True,width='stretch',column_config={
            'Model':tr('Model'),**{n:st.column_config.NumberColumn(tr(n),format='%.3f')
            for n in ['ROC AUC','Average precision','Brier score','Mean predicted PD','Observed default rate']}})
        st.markdown(tr('**Default choice: logistic regression.** The tree model is a challenger, not an automatic upgrade. Synthetic metrics illustrate validation, not expected real-world performance.'))
    d1, d2 = st.columns(2)
    d1.download_button(tr('Download calibration diagnostics'),diag.to_csv(index=False),'calibration_diagnostics.csv','text/csv', on_click='ignore')
    d2.download_button(tr('Download validation metrics'),metrics.to_csv(index=False),'model_validation.csv','text/csv', on_click='ignore')
