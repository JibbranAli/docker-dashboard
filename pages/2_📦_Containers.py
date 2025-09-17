import streamlit as st
import docker
import re

client = docker.from_env()
st.set_page_config(page_title="📦 Containers", layout="wide")

# ---------------------------
# 🌈 Custom CSS (kept same)
# ---------------------------
st.markdown("""
    <style>
    /* Background */
    .main {
        background: linear-gradient(to right, #0f2027, #203a43, #2c5364);
        color: white;
    }
    /* Titles */
    h1, h2, h3 {
        color: #11efef !important;
        font-weight: 700;
    }
    /* Metric cards */
    .stMetric {
        background: rgba(255,255,255,0.1);
        padding: 10px;
        border-radius: 15px;
        box-shadow: 0px 4px 10px rgba(0,0,0,0.3);
        color: white;
    }
    /* Buttons */
    div.stButton > button {
        background-color: #089cf1;
        color: white;
        border-radius: 12px;
        border: none;
        padding: 8px 16px;
        font-weight: bold;
        transition: 0.3s;
    }
    div.stButton > button:hover {
        background-color: #11efef;
        color: black;
        transform: scale(1.05);
    }
    /* Expander */
    .streamlit-expanderHeader {
        background: rgba(255,255,255,0.1);
        border-radius: 10px;
        color: #11efef !important;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------
# ⚡ Helper function to clean logs
# ---------------------------
def clean_logs(text: str) -> str:
    ansi_escape = re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    return ansi_escape.sub('', text)

# ---------------------------
# ⚡ Container Stats
# ---------------------------
st.title("📦 Container Management")

try:
    info = client.info()
    col1, col2, col3 = st.columns(3)
    col1.metric("Running Containers", info["ContainersRunning"])
    col2.metric("Stopped Containers", info["ContainersStopped"])
    col3.metric("Total Containers", info["Containers"])
except Exception as e:
    st.error(f"Docker error: {e}")

st.markdown("---")

# ---------------------------
# 🔍 List All Containers
# ---------------------------
st.subheader("🔍 All Containers")

containers = client.containers.list(all=True)

for c in containers:
    with st.expander(f"🐳 {c.name} ({c.short_id}) – {c.status}"):
        st.markdown(f"""
        **Image:** {c.image.tags}  
        **Status:** {c.status}  
        **Command:** {c.attrs['Config']['Cmd']}  
        **Ports:** {c.attrs['NetworkSettings']['Ports']}
        """)
        col1, col2, col3, col4, col5, col6 = st.columns(6)
        if col1.button("▶️ Start", key=f"start_{c.id}"):
            c.start(); st.rerun()
        if col2.button("⏸️ Stop", key=f"stop_{c.id}"):
            c.stop(); st.rerun()
        if col3.button("🔄 Restart", key=f"restart_{c.id}"):
            c.restart(); st.rerun()
        if col4.button("❌ Remove", key=f"remove_{c.id}"):
            c.remove(force=True); st.rerun()
        if col5.button("📜 Logs", key=f"logs_{c.id}"):
            raw_logs = c.logs(tail=50).decode(errors="ignore")
            st.code(clean_logs(raw_logs), language="bash")
        if col6.button("🔍 Inspect", key=f"inspect_{c.id}"):
            st.json(c.attrs)

st.markdown("---")

# ---------------------------
# 🆕 Run New Container
# ---------------------------
st.subheader("➕ Run New Container")

images = client.images.list()
volumes = client.volumes.list()
networks = client.networks.list()

with st.form("create_container", clear_on_submit=True):
    col1, col2 = st.columns(2)
    with col1:
        name = st.text_input("Container Name")
        image = st.selectbox("Select Image", [tag for img in images for tag in img.tags if tag] or ["nginx:latest"])
        cmd = st.text_input("Command (optional)", "/bin/bash")
    with col2:
        env_vars = st.text_area("Environment Variables (KEY=VALUE per line)")
        ports = st.text_area("Port Mapping (host:container per line)", "8080:80")
        volume = st.selectbox("Attach Volume (optional)", ["None"] + [v.name for v in volumes])
        network = st.selectbox("Attach Network (optional)", ["bridge"] + [n.name for n in networks])

    submitted = st.form_submit_button("🚀 Launch")
    if submitted:
        try:
            env_dict = dict(line.split("=", 1) for line in env_vars.splitlines() if "=" in line)
            port_dict = {p.split(":")[1]: p.split(":")[0] for p in ports.splitlines() if ":" in p}

            kwargs = {
                "name": name if name else None,
                "detach": True,
                "tty": True,
                "stdin_open": True,
                "environment": env_dict if env_vars else None,
                "ports": port_dict if ports else None,
                "network": network if network != "bridge" else None
            }
            if cmd:
                kwargs["command"] = cmd
            if volume != "None":
                kwargs["volumes"] = {volume: {"bind": "/data", "mode": "rw"}}

            container = client.containers.run(image, **kwargs)
            st.success(f"🚀 Started container `{container.name}`")
            st.rerun()
        except Exception as e:
            st.error(str(e))

st.markdown("---")

# ---------------------------
# 🖥️ Interactive Shell
# ---------------------------
st.subheader("🖥️ Container Shell")

running_containers = client.containers.list()
if running_containers:
    target = st.selectbox("Select Running Container", [c.name for c in running_containers])

    if "history" not in st.session_state:
        st.session_state.history = []

    command = st.text_input("Enter Command")

    if st.button("Run Command"):
        try:
            container = client.containers.get(target)
            result = container.exec_run(command)
            output = result.output.decode(errors="ignore") if result.output else ""
            st.session_state.history.append(f"$ {command}\n{clean_logs(output)}")
        except Exception as e:
            st.session_state.history.append(f"Error: {e}")

    st.text_area("Shell Output", "\n".join(st.session_state.history), height=300)
else:
    st.info("No running containers available.")

