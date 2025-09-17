import streamlit as st
import docker

client = docker.from_env()
st.title("💾 Manage Volumes")

for vol in client.volumes.list():
    with st.expander(vol.name):
        if st.button("❌ Remove", key=f"rm_vol_{vol.name}"):
            vol.remove(force=True)
            st.experimental_rerun()
        st.json(vol.attrs)

name = st.text_input("New Volume Name")
if st.button("➕ Create Volume"):
    client.volumes.create(name)
    st.success(f"Created volume {name}")
    st.experimental_rerun()

