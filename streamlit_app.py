import streamlit as st
import threading
import time
import json
import os
from chatgpt_register import run_batch

# ==================== 全局日志缓冲区 ====================
class LogBuffer:
    def __init__(self):
        self.logs = []
        self.lock = threading.Lock()
        self.is_running = False

    def add(self, msg):
        with self.lock:
            self.logs.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
            # 限制日志长度，防止内存溢出
            if len(self.logs) > 1000:
                self.logs.pop(0)

    def get_all(self):
        with self.lock:
            return "\n".join(self.logs)

    def clear(self):
        with self.lock:
            self.logs = []

# 初始化单例
if 'log_buffer' not in st.session_state:
    st.session_state.log_buffer = LogBuffer()

# ==================== 配置管理 ====================
CONFIG_PATH = "config.json"
def load_config():
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_config(config):
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)

# ==================== UI 布局 ====================
st.set_page_config(page_title="Codex 注册机 - 专业版", layout="wide")

st.markdown("""
<style>
    .reportview-container {
        background: #0e1117;
    }
    .stButton>button {
        width: 100%;
        border-radius: 10px;
        height: 3em;
        background-color: #4CAF50;
        color: white;
    }
    .log-window {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 20px;
        border-radius: 10px;
        font-family: 'Courier New', Courier, monospace;
        height: 500px;
        overflow-y: auto;
        white-space: pre-wrap;
    }
</style>
""", unsafe_allow_html=True)

st.title("🚀 Codex 注册机")
st.subheader("ChatGPT 批量自动注册工厂")

# 侧边栏配置
st.sidebar.header("⚙️ 系统配置")
config = load_config()

total_accounts = st.sidebar.number_input("注册数量", min_value=1, value=config.get("total_accounts", 3))
max_workers = st.sidebar.slider("并发并发数", min_value=1, max_value=10, value=3)
duckmail_bearer = st.sidebar.text_input("DuckMail Bearer Token", value=config.get("duckmail_bearer", ""), type="password")
proxy = st.sidebar.text_input("代理地址 (http://...)", value=config.get("proxy", ""))
output_file = st.sidebar.text_input("结果保存文件", value=config.get("output_file", "registered_accounts.txt"))

if st.sidebar.button("💾 保存配置"):
    config.update({
        "total_accounts": total_accounts,
        "duckmail_bearer": duckmail_bearer,
        "proxy": proxy,
        "output_file": output_file
    })
    save_config(config)
    st.sidebar.success("配置已保存！")

# 主区域
col1, col2 = st.columns([1, 2])

with col1:
    st.info("系统就绪。请确认配置后点击开始。")
    if not st.session_state.log_buffer.is_running:
        if st.button("▶️ 开始注册任务"):
            st.session_state.log_buffer.is_running = True
            st.session_state.log_buffer.clear()
            st.session_state.log_buffer.add("🚀 启动任务...")
            
            # 环境准备
            os.environ["DUCKMAIL_BEARER"] = duckmail_bearer
            
            # 运行线程
            def run_thread():
                try:
                    run_batch(
                        total_accounts=total_accounts,
                        output_file=output_file,
                        max_workers=max_workers,
                        proxy=proxy if proxy else None,
                        log_callback=st.session_state.log_buffer.add
                    )
                    st.session_state.log_buffer.add("✅ 所有任务已完成！")
                except Exception as e:
                    st.session_state.log_buffer.add(f"❌ 系统异常: {str(e)}")
                finally:
                    st.session_state.log_buffer.is_running = False

            threading.Thread(target=run_thread, daemon=True).start()
            st.rerun()
    else:
        st.warning("任务正在运行中...")
        if st.button("⏹️ 停止任务"):
            st.session_state.log_buffer.add("⚠️ 停止请求已发出 (待当前批次完成)")
            # 实际停止逻辑取决于 run_batch 是否支持中断

with col2:
    st.write("### 📝 实时运行日志")
    log_area = st.empty()
    
    # 模拟实时更新
    if st.session_state.log_buffer.is_running:
        for _ in range(1000): # 简单的轮询刷新
            log_area.markdown(f'<div class="log-window">{st.session_state.log_buffer.get_all()}</div>', unsafe_allow_html=True)
            time.sleep(1)
            if not st.session_state.log_buffer.is_running:
                break
    
    log_area.markdown(f'<div class="log-window">{st.session_state.log_buffer.get_all()}</div>', unsafe_allow_html=True)

st.divider()
st.caption("Codex Registration Machine v2.0 - Developed with Antigravity AI")
