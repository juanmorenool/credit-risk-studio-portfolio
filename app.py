"""Streamlit entry point; business logic lives in the creditstudio package."""
import html
from pathlib import Path
import pandas as pd
import streamlit as st
from creditstudio.data import AS_OF, demo
from creditstudio.model import score
from creditstudio.products import PRODUCTS, validate
from creditstudio.views import approval, compare_view, portfolio, validation
from creditstudio.views.components import apply_style
from creditstudio.views.i18n import LANGUAGE, formatter, select_enum, tr

st.set_page_config(page_title="Credit Risk Studio", page_icon="◆", layout="wide")
apply_style()

@st.cache_data(show_spinner=False)
def prepared():
    h,a=demo()
    return h,score(PRODUCTS['personal'],h,a,AS_OF)

@st.cache_data(show_spinner=False)
def prepared_upload(key,h,a,cutoff):
    p=PRODUCTS[key]
    valid=validate(h,p,True)
    return valid,score(p,valid,a,cutoff)

with st.container(key='studio-header'):
    brand, nav, data, lang = st.columns([2, 5, 1, 1.35], vertical_alignment='center')
    brand.markdown('<div class="studio-brand"><span aria-hidden="true">◩</span>'
                   '<strong>Credit Risk Studio<small>'+html.escape(tr('CREDIT LAB'))+'</small></strong></div>',
                   unsafe_allow_html=True)
    view = nav.radio(tr('View'), ['Portfolio','Approval lab','Policy comparison','Model validation'],
                     format_func=formatter(), horizontal=True, label_visibility='collapsed',
                     key='view', persist_state='session')
    lang.radio('Language / Idioma', ['en','es'], format_func=str.upper, horizontal=True,
               label_visibility='collapsed', key=LANGUAGE)
    data_panel = data.popover(tr('Data'), width='stretch')

with data_panel:
    st.subheader(tr('Data settings'), anchor=False)
    source=st.radio(tr('Data source'),['Synthetic demo','Load product data'],format_func=formatter(),key='data-source')
    key='personal'
    cutoff=AS_OF
    if source=='Load product data':
        key=select_enum(st, 'Product', PRODUCTS, name=lambda x:PRODUCTS[x].title, key='product-profile')
        cutoff=pd.Timestamp(st.date_input(tr('Last observable month'), value=AS_OF.date(), key='history-cutoff')).to_period('M').to_timestamp()
        st.caption(tr('Treat the selected month as fully observed. Use only non-sensitive demo data.'))
        # Streamlit file widgets still hash their label as well as their key.
        # Localize the visible caption, not the underlying uploader identity.
        st.caption(tr('Historical originations CSV'))
        hfile=st.file_uploader('Historical originations / Originaciones históricas',type='csv',
                               key='historical-upload',label_visibility='collapsed')
        st.caption(tr('New applications CSV'))
        afile=st.file_uploader('New applications / Nuevas solicitudes',type='csv',
                               key='application-upload',label_visibility='collapsed')
        st.caption(tr('Two CSVs required · {n} of 2 attached', n=int(hfile is not None)+int(afile is not None)))
        for t in ('history','applications'):
            path=Path(__file__).parent/'templates'/f'{key}_{t}.csv'
            st.download_button(tr(f'{t.capitalize()} template'),path.read_bytes(),file_name=path.name,mime='text/csv')
    st.divider()
    st.caption(tr('Educational portfolio project. No customer data. Not credit, accounting or regulatory advice.'))

product=PRODUCTS[key]
st.markdown(f"""
<div class="studio-context">
<span>{html.escape(tr('Portfolio project').upper())} / {html.escape(tr(product.title).upper())} / COLOMBIA</span>
<span class="studio-status">{html.escape(tr('Synthetic demo' if source == 'Synthetic demo' else 'Uploaded data mode'))}</span>
</div>
""",unsafe_allow_html=True)


if source=='Synthetic demo':
    hist,(apps,metrics,points,splits)=prepared()
else:
    if not hfile or not afile:
        st.info(tr('Upload both CSVs to run the same workflow for your product. The data templates are under Data.'))
        st.stop()
    try:
        hist,(apps,metrics,points,splits)=prepared_upload(key,pd.read_csv(hfile,dtype={'account_id':str}),pd.read_csv(afile,dtype={'account_id':str}),cutoff)
    except (ValueError,TypeError,pd.errors.ParserError) as exc:
        st.error(tr('Inputs not ready'))
        with st.expander(tr('Technical details')):
            st.text(str(exc))
        st.stop()
st.caption(tr('Observation cutoff: {date}  ·  Currency: COP  ·  Default definition: first 90+ DPD within 12 months', date=cutoff.strftime('%Y-%m')))


if view=='Portfolio':
    portfolio.render(hist,cutoff)
elif view=='Approval lab':
    approval.render(apps,product)
elif view=='Model validation':
    validation.render(metrics,points,splits)
else:
    compare_view.render(apps,product)
