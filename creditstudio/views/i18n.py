"""Central presentation catalog. Never translate business keys or export schemas."""
from pathlib import Path

import streamlit as st

LANGUAGE = 'display-language'
ES = dict(line.split('|',1) for line in
          Path(__file__).with_name('es.txt').read_text(encoding='utf-8').splitlines()
          if line and not line.startswith('#'))


def translate(message, language='en', **values):
    phrase = ES.get(message, message) if language == 'es' else message
    return phrase.format(**values) if values else phrase


def formatter():
    """Capture this render language for widgets serialized outside the app runner."""
    language = st.session_state.get(LANGUAGE,'en')
    return lambda value: translate(value, language)


def tr(message, **values):
    return translate(message, st.session_state.get(LANGUAGE,'en'), **values)


def localized_columns(dataframe, labels=None, values=()):
    """Translate a view copy; original column names and values stay canonical."""
    out = dataframe.copy()
    for field in values:
        if field in out:
            out[field] = out[field].map(lambda value: tr(value) if isinstance(value,str) else value)
    return out.rename(columns={k:tr((labels or {}).get(k,k)) for k in out.columns})


def select_enum(container, message, options, *, key, index=0, name=str):
    """Remount localized selectbox text but keep the chosen canonical value."""
    options = list(options)
    lang = st.session_state.get(LANGUAGE,'en')
    saved = f'choice-{key}'
    localized_key = f'{key}-{lang}'
    if st.session_state.get(saved) not in options:
        st.session_state[saved] = options[index]
    if st.session_state.get(localized_key) != st.session_state[saved]:
        st.session_state[localized_key] = st.session_state[saved]

    def remember():
        st.session_state[saved] = st.session_state[localized_key]

    return container.selectbox(translate(message,lang),options,key=localized_key,index=None,
        format_func=lambda value:translate(name(value),lang),on_change=remember)
