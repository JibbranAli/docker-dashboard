import streamlit as st
import docker
import plotly.graph_objects as go

client = docker.from_env()
st.title("📊 Logs & Monitoring")

containers = client.containers.list()
selected = st.selectbox("Select Container", [c.name for c in containers])

if selected:
    container = client.containers.get(selected)

    # Logs
    st.subheader("📜 Logs")
    logs = container.logs(tail=50).decode()
    st.text_area("Logs", logs, height=250)

    if st.button("🔄 Refresh Logs"):
        st.experimental_rerun()

    # Stats
    st.subheader("📈 Resource Usage")
    stats = container.stats(stream=False)

    cpu_total = stats["cpu_stats"]["cpu_usage"]["total_usage"]
    mem_usage = stats["memory_stats"]["usage"] / (1024*1024)
    mem_limit = stats["memory_stats"]["limit"] / (1024*1024)

    col1, col2 = st.columns(2)
    col1.metric("CPU Total", f"{cpu_total}")
    col2.metric("Memory", f"{mem_usage:.2f} MB / {mem_limit:.2f} MB")

    # Memory Gauge
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=mem_usage,
        gauge={'axis': {'range': [None, mem_limit]}},
        title={'text': "Memory Usage (MB)"}
    ))
    st.plotly_chart(fig, use_container_width=True)

