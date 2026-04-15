import os
import streamlit as st

os.environ["DASHSCOPE_API_KEY"] = "sk-a89c251393ea4d6fb6fd24fe78899e9b"

from datetime import datetime
import time
from agent.react_agent import ReactAgent

DASHSCOPE_API_KEY = os.environ.get("DASHSCOPE_API_KEY", "")
if not DASHSCOPE_API_KEY:
    st.error("⚠️ 未配置 DASHSCOPE_API_KEY 环境变量，请在系统环境变量中设置后再启动。")
    st.stop()

st.set_page_config(
    page_title="指间桥 — AI 手语翻译助手",
    page_icon="🤟",
    layout="wide",
)

st.title("指间桥 🤟 AI 手语翻译助手")
st.caption("基于云边协同的AI手语翻译系统 | V0.0")

with st.sidebar:
    st.header("关于指间桥")
    st.markdown("""
    指间桥是一款面向听障人士的AI手语翻译智能眼镜，实现：
    - 🤟 手语 → 语音（实时）
    - 🗣️ 语音 → 文字/手语（双向）
    - 🌐 中文 + 8种主流语言

    **技术栈**：VOSK + MediaPipe + OpenClaw + 通义多模态

    ---
    你可以问我：
    - 翻译准确率怎么样？
    - 户外能用吗？
    - 生成我的翻译使用报告
    """)
    st.divider()
    if st.button("🗑️ 清空对话"):
        if "message" in st.session_state:
            st.session_state["message"] = []
        st.rerun()

st.divider()

if "agent" not in st.session_state:
    st.session_state["agent"] = ReactAgent()

if "message" not in st.session_state:
    st.session_state["message"] = []

for message in st.session_state["message"]:
    with st.chat_message(message["role"]):
        st.write(message["content"])

prompt = st.chat_input("输入你想问的...")

if prompt:
    with st.chat_message("user"):
        st.write(prompt)
    st.session_state["message"].append({"role": "user", "content": prompt})

    response_messages = []
    with st.spinner("🤟 翻译助手思考中..."):
        res_stream = st.session_state["agent"].execute_stream(prompt)

        def capture(generator, cache_list):
            for chunk in generator:
                cache_list.append(chunk)
                for char in chunk:
                    time.sleep(0.01)
                    yield char

        with st.chat_message("assistant"):
            st.write_stream(capture(res_stream, response_messages))

    st.session_state["message"].append({"role": "assistant", "content": "".join(response_messages)})
