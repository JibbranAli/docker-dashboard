import streamlit as st
import docker
import os
import subprocess
from datetime import datetime
import google.generativeai as genai
import pandas as pd

# ---------------------------
# 🌈 Custom CSS
# ---------------------------
st.markdown("""
    <style>
    .main {
        background: linear-gradient(to right, #0f2027, #203a43, #2c5364);
        color: white;
    }
    h1, h2, h3 {
        color: #11efef !important;
        font-weight: 700;
    }
    .stMetric {
        background: rgba(255,255,255,0.1);
        padding: 10px;
        border-radius: 15px;
        box-shadow: 0px 4px 10px rgba(0,0,0,0.3);
        color: white;
    }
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
    .streamlit-expanderHeader {
        background: rgba(255,255,255,0.1);
        border-radius: 10px;
        color: #11efef !important;
        font-weight: bold;
    }
    </style>
""", unsafe_allow_html=True)

# ---------------------------
# 🐳 Docker Client
# ---------------------------
client = docker.from_env()

st.title("🖼️ Manage Docker Images")

# ---------------------------
# Utility Functions
# ---------------------------
def safe_call(func, *args, **kwargs):
    """Wrap a function call, return (result, error)"""
    try:
        result = func(*args, **kwargs)
        return result, None
    except Exception as e:
        return None, e

def short_id(img_id):
    return img_id.split(":")[1][:12] if ":" in img_id else img_id[:12]

def human_size(size_bytes):
    if size_bytes is None:
        return "0B"
    for unit in ['B','KB','MB','GB','TB']:
        if size_bytes < 1024:
            return f"{size_bytes:.2f}{unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f}PB"

def list_images():
    return client.images.list()

def pull_image(image_name):
    """Pull Docker image using subprocess and return output"""
    cmd = ["docker", "pull", image_name]
    process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output_lines = []
    for line in process.stdout:
        output_lines.append(line.strip())
    process.wait()
    if process.returncode != 0:
        raise Exception("\n".join(output_lines))
    return "\n".join(output_lines)

# ---------------------------
# List Local Images
# ---------------------------
st.subheader("📋 Local Images")
images, err = safe_call(list_images)
if err:
    st.error(f"Error fetching images: {err}")
else:
    rows = []
    for img in images:
        tags = img.tags or ["<none>:<none>"]
        for tag in tags:
            rows.append({
                "ID": short_id(img.id),
                "Repo:Tag": tag,
                "Size": human_size(img.attrs.get("Size"))
            })
    if rows:
        st.table(pd.DataFrame(rows))
    else:
        st.info("No local images found.")

st.markdown("---")

# ---------------------------
# Pull Image Form (Docker Hub)
# ---------------------------
with st.expander("⬇️ Pull an image from Docker Hub"):
    with st.form("pull_image_form"):
        image_name = st.text_input("Image name (e.g., nginx:latest)", value="nginx:latest")
        submit_pull = st.form_submit_button("Pull")
        if submit_pull:
            res, err = safe_call(pull_image, image_name.strip())
            if err:
                st.error(f"❌ Pull failed for '{image_name.strip()}'")
                st.text(f"Error: {err}")
            else:
                st.success(f"✅ Pulled '{image_name.strip()}' successfully")
                st.text(res)

st.markdown("---")

# ---------------------------
# 🔨 Build Image from Dockerfile
# ---------------------------
st.subheader("🔨 Build Image from Local Dockerfile")

dockerfile_path = st.text_input("Dockerfile Directory Path")
tag = st.text_input("Tag (e.g. myapp:latest)")
if st.button("Build"):
    if dockerfile_path and tag:
        try:
            with st.spinner(f"⚡ Building image {tag} ..."):
                img, logs = client.images.build(path=dockerfile_path, tag=tag, rm=True)
            st.success(f"✅ Built image {tag}")
            for chunk in logs:
                if "stream" in chunk:
                    st.text(chunk["stream"].strip())
        except Exception as e:
            st.error(str(e))
    else:
        st.warning("Provide Dockerfile path and tag.")

st.markdown("---")

# ---------------------------
# 🤖 AI Dockerfile Generator
# ---------------------------
st.subheader("🤖 AI-Powered Dockerfile Generator")

genai.configure(api_key="YOUR_GEMINI_API_KEY")

ai_prompt = st.text_area("Describe the image (e.g., Flask app with Python 3.10)")

if st.button("✨ Generate Dockerfile"):
    if ai_prompt:
        with st.spinner("🤖 Generating Dockerfile with Gemini..."):
            try:
                model = genai.GenerativeModel("gemini-1.5-flash")
                response = model.generate_content(f"""
                You are a Dockerfile generator.
                User request: {ai_prompt}
                Return ONLY valid Dockerfile instructions.
                No explanations, markdown, or comments.
                """)
                dockerfile_content = response.text.strip()
                dockerfile_content = dockerfile_content.replace("```dockerfile", "").replace("```", "").strip()
                st.session_state["dockerfile_ai"] = dockerfile_content
                st.success("✅ Dockerfile generated!")
                st.code(dockerfile_content, language="dockerfile")
            except Exception as e:
                st.error(f"Gemini error: {e}")
    else:
        st.warning("Enter a description first.")

# ---------------------------
# 🚀 Build AI Generated Dockerfile
# ---------------------------
if "dockerfile_ai" in st.session_state:
    st.subheader("📝 Generated Dockerfile")
    st.code(st.session_state["dockerfile_ai"], language="dockerfile")

    tag_ai = st.text_input("Tag for AI-generated image (e.g. aiapp:latest)", key="ai_tag")
    if st.button("🚀 Build AI Image"):
        if st.session_state["dockerfile_ai"] and tag_ai:
            try:
                dockerfile_path = os.path.join(os.getcwd(), "Dockerfile.ai")
                with open(dockerfile_path, "w") as f:
                    f.write(st.session_state["dockerfile_ai"])
                with st.spinner(f"⚡ Building image '{tag_ai}' from AI Dockerfile..."):
                    img, logs = client.images.build(
                        path=".", dockerfile="Dockerfile.ai", tag=tag_ai, rm=True
                    )
                st.success(f"✅ Built image {tag_ai}")
                for chunk in logs:
                    if "stream" in chunk:
                        st.text(chunk["stream"].strip())
            except Exception as e:
                st.error(f"Build error: {e}")
        else:
            st.error("Dockerfile or tag missing.")

