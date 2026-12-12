import os
import streamlit as st

st.set_page_config(page_title="reponex", page_icon="🔎")
st.title("🔎 reponex")
st.caption("Find beginner-friendly GitHub issues that match your skills.")

# logic.py creates the Gemini client on import, so check the key first
if not os.getenv("GEMINI_API_KEY"):
    st.error("GEMINI_API_KEY is missing. Add it under Secrets (Streamlit Cloud) "
             "or set it in your terminal before running locally.")
    st.stop()

from logic import get_picks  # noqa: E402

skills_text = st.text_input("Languages you know (comma separated)", "Python, JavaScript")

if st.button("Find issues", type="primary"):
    skills = [s.strip() for s in skills_text.split(",") if s.strip()][:5]
    if not skills:
        st.warning("Enter at least one language.")
    else:
        with st.spinner("Searching GitHub and asking Gemini..."):
            picks = get_picks(skills)
        for p in picks:
            with st.container(border=True):
                st.subheader(p.get("repo", ""))
                st.write(p.get("why_it_fits", ""))
                st.markdown(f"[Open the issue]({p.get('url', '')})")
                with st.expander("Steps to get started"):
                    for n, step in enumerate(p.get("steps", []), 1):
                        st.write(f"{n}. {step}")
