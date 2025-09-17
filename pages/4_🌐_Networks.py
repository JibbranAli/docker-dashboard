import streamlit as st
import docker

client = docker.from_env()
st.title("🌐 Manage Networks")

for net in client.networks.list():
    with st.expander(f"{net.name} ({net.short_id})"):
        if st.button("❌ Remove", key=f"rm_net_{net.id}"):
            net.remove()
            st.experimental_rerun()
        st.json(net.attrs)

name = st.text_input("New Network Name")
if st.button("➕ Create Network"):
    client.networks.create(name)
    st.success(f"Created network {name}")
    st.experimental_rerun()

