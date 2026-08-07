"""
pdf_viewer.py
-------------
Displays an uploaded PDF inside Streamlit.
"""

import base64
import streamlit as st


def show_pdf_inline(
    pdf_bytes: bytes,
    height: int = 600,
):
    """Display PDF bytes in an iframe."""

    if not pdf_bytes:
        st.warning("No PDF available.")
        return

    encoded_pdf = base64.b64encode(
        pdf_bytes
    ).decode("utf-8")

    iframe = f"""
    <iframe
        src="data:application/pdf;base64,{encoded_pdf}"
        width="100%"
        height="{height}"
        style="border: 1px solid #ddd;
               border-radius: 8px;"
        type="application/pdf">
    </iframe>
    """

    st.markdown(
        iframe,
        unsafe_allow_html=True,
    )
