"""MISSION ENDEAVOUR - the game page (Kaylin Patatanian's individual project, AME 310).

The whole game runs inside one interactive 3-D window (shuttle3d.html_game): the real STS-134 ascent plays and
slows into each hold; a briefing card with an animated visual and Mission Control's Go / No-Go questions appear over
the moving scene; two stages also have a diffuser design task whose result shows up live in the 3-D view.
The diffuser equations inside the game are the same as diffuser_model.py (checked against it in the tests).
This page adds a reference section underneath: every briefing at all three levels, and the sources.
"""
import streamlit as st
import streamlit.components.v1 as components

import ascent
import mission_content as MC
import shuttle3d

CTX = {}


def setup(**kw):
    CTX.update(kw)


@st.cache_data(show_spinner=False)
def _game_html():
    return shuttle3d.html_game(height=780)


def page():
    st.markdown('<div class="mstrip"><span class="k">AME 310 · INDIVIDUAL PROJECT · KAYLIN PATATANIAN</span>'
                '<span class="t">Mission <b>Endeavour</b>: fly STS-134 to orbit, one GO at a time</span></div>',
                unsafe_allow_html=True)
    components.html(_game_html(), height=790)
    CTX.get('caption', st.caption)(
        '<b>How to play:</b> pick a level and press Start. The launch plays and slows into a hold; read the briefing on the '
        'left (its picture moves with the flight), answer Mission Control on the right, then press GO and watch the event. '
        'Stages 1 and 6 also ask you to design a diffuser: move the sliders until all 8 lights are green. Top-right buttons: '
        'labels, cinematic camera, crew cam (Kaylin and Junie), and 👁 to hide the cards and see the whole scene. '
        'Drag in the scene to look around, scroll to zoom.')
    with st.expander('Reference: every briefing at every level'):
        for s in ascent.STAGES:
            st.markdown(f'#### Stage {s["n"]}: {s["title"]} ({s["when"]})')
            for L in range(3):
                st.markdown(f'**{MC.LEVELS[L]}**')
                for kind, body in MC.LEARN[s['id']][L]:
                    st.markdown(body) if kind == 'md' else st.latex(body)
    with st.expander('Fact check: where every number comes from'):
        st.markdown('Course tables: Borgnakke & Sonntag Tables A.2 (critical points), A.4 (water), A.5 (ideal-gas cp, R), '
                    'A.10 (enthalpy of formation), B.1.1 and B.1.2 (saturated water). Class notes: SSSF devices (nozzle, '
                    'diffuser, turbine, compressor), phases of a pure substance, generalized compressibility, free convection.')
        for t, u in MC.SOURCES:
            st.markdown(f'- [{t}]({u})')
        st.caption('Planet and Moon positions are computed from NASA/JPL orbital elements for 12:56 UTC on 16 May 2011 and '
                   'checked against known events (Venus–Jupiter 0.6° apart on 11 May 2011, full Moon on 17 May 2011). The '
                   'pump-diffuser inlet values are teaching values sized like one stage of the real pump.')
