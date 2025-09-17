import streamlit as st
import docker

client = docker.from_env()
st.title("🧹 System Cleanup")

if st.button("🗑️ Prune Containers"):
    client.containers.prune()
    st.success("Removed all stopped containers")

if st.button("🗑️ Prune Images"):
    client.images.prune()
    st.success("Removed all unused images")

if st.button("🗑️ Prune Volumes"):
    client.volumes.prune()
    st.success("Removed all unused volumes")

if st.button("🗑️ Prune Networks"):
    client.networks.prune()
    st.success("Removed all unused networks")

if st.button("🗑️ Full System Prune"):
    client.containers.prune()
    client.images.prune()
    client.volumes.prune()
    client.networks.prune()
    st.success("Docker system cleaned up")

