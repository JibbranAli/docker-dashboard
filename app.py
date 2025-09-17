import streamlit as st
import docker

st.set_page_config(page_title="🐳 Docker Dashboard", layout="wide")
client = docker.from_env()

st.title("🐳 Docker Management Dashboard")
st.markdown("Manage your Docker environment from one place!")

try:
    info = client.info()
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Running Containers", info['ContainersRunning'])
    col2.metric("Total Containers", info['Containers'])
    col3.metric("Images", info['Images'])
    col4.metric("Docker Version", info['ServerVersion'])
except Exception as e:
    st.error(f"❌ Docker connection error: {e}")

