import streamlit as st

from src.predict import predict
from src.preprocess import config
from src.train import load_model


@st.cache_resource
def model():
    return load_model()


st.title("Поиск замены трубы")

query = st.text_input("Наименование трубы", placeholder="Труба бесшовная 159х6 К52")

if st.button("Найти замену", type="primary"):
    if not query.strip():
        st.info("Введите описание трубы")
        st.stop()

    cfg = config()
    rows = predict(query, model(), cfg)

    if not rows:
        st.info("Подходящих вариантов не найдено")
        st.stop()

    if rows[0]["confidence"] < cfg["confidence_threshold"]:
        st.warning("Низкая уверенность. Требуется анализ эксперта")

    for row in rows:
        st.write(f"{row['candidate']} — {row['confidence'] * 100:.1f} %")