import redshift_connector
import pandas as pd
import streamlit as st


@st.cache_data(ttl=300)
def run_query(sql: str) -> pd.DataFrame:
    conn = redshift_connector.connect(
        host=st.secrets["redshift"]["host"],
        database=st.secrets["redshift"]["database"],
        user=st.secrets["redshift"]["user"],
        password=st.secrets["redshift"]["password"],
        port=5439,
    )
    conn.autocommit = True
    cur = conn.cursor()
    cur.execute(sql)
    df = pd.DataFrame(cur.fetchall(), columns=[desc[0] for desc in cur.description])
    cur.close()
    conn.close()
    return df
