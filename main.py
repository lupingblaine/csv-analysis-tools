import sqlite3

import openai
import pandas as pd
import streamlit as st

from utils import MODELS, dataframe_agent


def render_result(result):
    if "answer" in result:
        st.write(result["answer"])
        return

    kind, values = next(iter(result.items()))
    frame = pd.DataFrame(**values)
    if frame.empty:
        st.info("No matching rows.")
    elif kind == "table":
        st.dataframe(frame)
    else:
        charts = {"bar": st.bar_chart, "line": st.line_chart, "scatter": st.scatter_chart}
        if len(frame.columns) < 2 or not frame.columns.is_unique:
            raise ValueError("Invalid chart columns")
        charts[kind](frame, x=frame.columns[0], y=frame.columns[1:].tolist())


st.title("💡 CSV data analysis intelligent tool")
with st.sidebar:
    provider = st.selectbox("AI provider", list(MODELS))
    model = MODELS[provider]
    st.caption(f"Model · {model}")
    # Keep each credential in this session when its widget is hidden.
    saved_key = f"saved_key_{provider}"
    api_key = st.text_input(
        f"{provider} API key", type="password", key=f"key_{provider}",
        value=st.session_state.get(saved_key, ""),
    ).strip()
    st.session_state[saved_key] = api_key
    key_url = ("https://aistudio.google.com/apikey" if provider == "Gemini"
               else "https://platform.openai.com/api-keys")
    st.markdown(f"[Get a {provider} API key]({key_url})")
    st.caption(f"{provider} receives your question, column details and first five rows. "
               "Text answers also send the query result.")
    if provider == "Gemini":
        st.caption("Google may use free-tier data to improve its products. "
                   "Avoid sharing sensitive data.")

data = st.file_uploader("Upload your data file (CSV format):", type="csv")
if data is not None:
    try:
        df = pd.read_csv(data)
    except (ValueError, UnicodeError):
        st.error("Please upload a valid UTF-8 CSV with column headers.")
        st.stop()
    with st.expander("Raw data"):
        st.dataframe(df)

query = st.text_area("Ask a question, request a table, or describe a scatter, line or bar chart.").strip()
if st.button("Generate answers"):
    if not api_key or data is None or not query:
        st.info("Enter an API key, upload a CSV and enter a question.")
        st.stop()
    with st.spinner("AI is thinking, please wait..."):
        try:
            render_result(dataframe_agent(api_key, df, query, provider))
        except openai.NotFoundError:
            st.error(f"{provider} returned 404. Check access to {model} and the API endpoint. "
                     f"The app owner can change {provider.upper()}_MODEL in Streamlit Secrets.")
        except openai.BadRequestError:
            st.error(f"{provider} rejected the request. Check your API key, model and input size.")
        except openai.AuthenticationError:
            st.error(f"Check your {provider} API key.")
        except openai.PermissionDeniedError:
            st.error(f"Check your API project permissions for {model}.")
        except openai.RateLimitError:
            st.error(f"Check your {provider} quota or try again later.")
        except openai.APIError:
            st.error(f"{provider} request failed. Check your connection and model settings.")
        except (sqlite3.Error, ValueError, TypeError):
            st.error("Could not display the analysis. Try a simpler question or fewer rows.")
