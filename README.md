<div align="center">

# 🤟 指间桥

**无界之窗 — 基于云边协同的AI手语翻译系统**

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg)](https://streamlit.io)
[![LangGraph](https://img.shields.io/badge/LangGraph-0.2+-green.svg)](https://github.com/langchain-ai/langgraph)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

*让每一双手都被听见*

</div>

---

## 📖 项目简介

指间桥是一款面向听障人士的 AI 手语翻译智能眼镜系统，实现 **手语 ⇌ 语音双向实时翻译**。

本项目是指间桥的 **AI 交互中枢**——基于 RAG + ReAct Agent 构建的智能助手，能回答翻译系统技术问题、结合天气给出环境使用建议、生成用户翻译使用报告。

> **当前版本 V0.0**：底层框架 + AI 交互中枢。端侧 VOSK/MediaPipe 和边侧 OpenClaw 管道为规划中架构，当前仅云端推理链路可用。

---

## 🏗️ 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                     指间桥翻译系统                        │
├──────────┬──────────────────┬───────────────────────────┤
│  端侧(眼镜)  │   边侧(手机/网关)     │      云端             │
├──────────┼──────────────────┼───────────────────────────┤
│ VOSK离线ASR │ OpenClaw数据管道   │ 通义多模态大模型         │
│ MediaPipe   │ 预处理/压缩       │ 手语模型推理             │
│ 双阵列麦克风  │ 中继通信          │ 翻译结果后处理           │
│ AR显示模块   │                  │ 用户数据分析             │
└──────────┴──────────────────┴───────────────────────────┘
         │              │                    │
         └──────────────┼────────────────────┘
                        ▼
              ┌──────────────────┐
              │  AI 交互中枢(本项目)  │
              │  RAG + ReAct Agent │
              └──────────────────┘
```

---

## ✨ 功能特性

| 功能 | 说明 |
|------|------|
| 🤟 翻译系统问答 | 回答翻译准确率、场景适配、使用指南等技术问题 |
| 🌤️ 环境智能适配 | 结合实时天气，给出翻译设备使用建议（暴雨/高温/严寒） |
| 📊 翻译使用报告 | 生成用户翻译数据报告，含场景分析 + 优化建议 |
| 🔍 RAG 知识检索 | 基于 ChromaDB 向量检索，精准匹配产品知识库 |
| 🧠 ReAct 推理 | 思考→行动→观察→再思考，多步推理解决复杂问题 |

---

## 🛠️ 技术栈

| 层级 | 技术 | 用途 |
|------|------|------|
| LLM | 通义千问 qwen3-max | 对话推理 + 报告生成 |
| Embedding | text-embedding-v4 | 知识库向量化 |
| 向量库 | ChromaDB | 知识检索存储 |
| Agent | LangGraph ReAct | 多步工具调用推理 |
| 前端 | Streamlit | Web 交互界面 |
| 地理/天气 | 高德 API | IP 定位 + 天气查询 |

---

## 🚀 快速启动

### 环境要求

- Python 3.10+
- 通义千问 API Key（[申请地址](https://dashscope.console.aliyun.com/)）
- 高德 Web 服务 API Key（[申请地址](https://lbs.amap.com/)）

### 安装步骤

```bash
# 1. 克隆项目
git clone https://github.com/SijiaTech/zhijianqiao.git
cd zhijianqiao

# 2. 安装依赖
pip install -r requirements.txt

# 3. 配置 API Key
# 方式一：环境变量（推荐）
export DASHSCOPE_API_KEY="sk-your-dashscope-key"

# 方式二：Windows 系统环境变量设置
# 系统属性 → 高级 → 环境变量 → 新建 DASHSCOPE_API_KEY

# 4. 配置高德 Key
# 编辑 config/agent.yml，填入你的高德 Key
# gaodekey: "你的高德key"

# 5. 启动
streamlit run app.py
```

启动后浏览器打开 `http://localhost:8501` 即可使用。

---

## 📁 项目结构

```
zhijianqiao/
├── app.py                    # Streamlit 入口
├── requirements.txt          # Python 依赖
├── agent/
│   ├── react_agent.py        # ReAct Agent 核心
│   └── tools/
│       ├── agent_tools.py    # 工具定义（RAG/天气/报告等）
│       └── middleware.py     # 中间件（监控/提示词切换）
├── rag/
│   ├── rag_service.py        # RAG 检索服务
│   └── vector_store.py       # 向量库管理
├── model/
│   └── factory.py            # 模型工厂（通义千问 + Embedding）
├── prompts/
│   ├── main_prompt.txt       # 系统提示词
│   ├── rag_summarize.txt     # RAG 总结提示词
│   └── report_prompt.txt     # 报告生成提示词
├── data/
│   ├── 指间桥知识库.txt        # 知识库（核心产品信息）
│   └── external/
│       └── records.csv       # 模拟用户翻译使用记录
├── config/
│   ├── rag.yml               # 模型配置
│   ├── chroma.yml            # 向量库配置
│   ├── prompts.yml           # 提示词路径配置
│   └── agent.yml             # Agent 配置
└── utils/
    ├── config_handler.py     # YAML 配置加载
    ├── file_handler.py       # 文件处理 / MD5
    ├── logger_handler.py     # 日志
    ├── path_tool.py          # 路径工具
    └── prompt_loader.py      # 提示词加载
```

---

## 🎯 版本规划

| 版本 | 内容 | 状态 |
|------|------|------|
| **V0.0** | 底层框架 + AI 交互中枢（RAG + ReAct Agent） | ✅ 当前 |
| **V1.0** | 端侧 VOSK + MediaPipe 集成，基础手语识别 | 🔜 规划中 |
| **V2.0** | 云边协同 + 多语言翻译 + OpenClaw 数据管道 | 🔜 规划中 |

---

## 👥 团队

**思嘉科技有限公司**

| 成员 | 角色 |
|------|------|
| 李向杰 | CEO / 技术总监 |
| 向阳 | 联合创始人 / COO |
| 袁思嘉 | 联合创始人 / 设计总监 |

---

## 📄 许可证

本项目基于 [MIT License](LICENSE) 开源。

---

<div align="center">

**让科技跨越无声的边界** 🤟

</div>
