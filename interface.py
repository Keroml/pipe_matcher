"""Общая тема приложений."""
import streamlit as st


def heading(title, description, number):
    st.set_page_config(page_title=title, layout="wide")
    st.markdown("""
<style>
.block-container {max-width:1080px; padding-top:4.6rem; padding-bottom:3rem}
[data-testid="stAppViewContainer"] {background-color:#050607}
.vs-top {display:flex; align-items:center; gap:12px; padding-bottom:18px;
         border-bottom:1px solid #293237; color:#b5c5c6; font-size:12px;
         letter-spacing:.13em; font-weight:600; text-transform:uppercase}
.vs-sign {display:inline-flex; gap:4px; transform:skew(-20deg); margin:0 3px}
.vs-sign i {display:block; width:5px; height:18px; background:#63e2c6}
.vs-sign i:nth-child(2) {opacity:.72}
.vs-sign i:nth-child(3) {opacity:.44}
.vs-id {margin-left:auto; color:#76e3ca; letter-spacing:.08em; font:600 13px monospace}
.vs-hero {position:relative; isolation:isolate; overflow:hidden; padding:32px 0 30px}
.vs-hero h1 {font-size:clamp(31px,4vw,47px); padding:0; margin:0 0 12px;
             font-weight:650; letter-spacing:-.04em; line-height:1.13; color:#f5fbfa}
.vs-intro {max-width:70%; color:#b1bfbe; font-size:17px; line-height:1.5}
.vs-art {position:absolute; right:22px; width:160px; height:110px;
         top:50%; transform:translateY(-50%);z-index:-1;background:radial-gradient(#253332 1px,transparent 1px) 0 0/12px 12px}
.vs-art i {position:absolute; width:100px;height:53px;left:30px;top:15px;
           border:1.6px solid #65dac2; border-radius:4px; background:#0a1c1c;transform:skewY(-13deg)}
.vs-art i:nth-child(1){top:40px;opacity:.38}
.vs-art i:nth-child(2){top:28px;opacity:.65}
.p2 i {width:64px;height:64px; border-radius:50%; top:20px!important;
       left:27px;box-shadow:inset 0 0 0 8px #112c28; transform:skewY(-12deg)}
.p2 i:nth-child(1){left:71px}
.p2 i:nth-child(2){left:49px}
.p3 i {height:4px;left:16px;top:54px!important;width:48px;transform:rotate(-38deg);border:0;background:#65dac2}
.p3 i:nth-child(1){left:91px;top:43px!important;width:61px;transform:rotate(-48deg);opacity:1}
.p3 i:nth-child(2){left:54px;top:53px!important;width:47px;transform:rotate(35deg)}
[data-testid="stFileUploaderDropzone"] {background:#0e1517;border:1px dashed #456460;
                                         border-radius:12px; padding:20px; min-height:104px}
[data-testid="stFileUploaderDropzone"] button,button[kind="primary"],button[kind="primaryFormSubmit"] {
 background:#72e3c9!important; color:#051814!important; border:0!important; border-radius:9px; font-weight:600}
[data-testid="stFileUploaderDropzone"] button:hover,button[kind="primary"]:hover,
button[kind="primaryFormSubmit"]:hover {background:#99f5de!important}
[data-testid="stCode"] pre code {font-size:clamp(18px,2vw,25px); color:#94efdc}
[data-testid="stForm"] {padding:0; border:none}
[data-testid="stImage"] img {border-radius:12px}
[data-testid="stCaptionContainer"] {color:#b4c3c4}
@media (max-width:860px){.vs-art {display:none}.vs-intro {max-width:100%}.vs-hero {padding:22px 0}
 .vs-top {font-size:10px;letter-spacing:.06em}.vs-id {font-size:11px}}
</style>
""", unsafe_allow_html=True)
    st.markdown(f"""
<div class="vs-top"><span class="vs-sign" aria-hidden="true"><i></i><i></i><i></i></span>
Нейронные сети <span class="vs-id">ПРОЕКТ {number:02d} / 03</span></div>
<div class="vs-hero"><h1>{title}</h1>
<div class="vs-intro">{description}</div>
<div class="vs-art p{number}" aria-hidden="true"><i></i><i></i><i></i></div></div>
""", unsafe_allow_html=True)
