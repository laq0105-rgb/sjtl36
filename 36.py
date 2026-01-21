import streamlit as st
import math
from datetime import datetime

# 1. 页面基本配置
st.set_page_config(page_title="矿热炉参数推演系统", layout="wide")

# 2. 密码保护逻辑 (授权码: tl343005)
if "password_correct" not in st.session_state:
    st.session_state["password_correct"] = False

if not st.session_state["password_correct"]:
    st.markdown("<h3 style='text-align: center;'>系统安全验证</h3>", unsafe_allow_html=True)
    _, center_col, _ = st.columns([1, 1, 1])
    with center_col:
        input_pwd = st.text_input("请输入访问授权密码", type="password")
        if st.button("确认登录"):
            if input_pwd == "tl343005":
                st.session_state["password_correct"] = True
                st.rerun()
            else:
                st.error("密码错误")
    st.stop()

# 3. 彻底修复复位逻辑：将数据强行归零
def reset_to_zero():
    # 强制将所有业务数值设为 0 或基准值
    st.session_state.p_active = 0.0
    st.session_state.u_sys_common = 1.0  # 设为1防止计算公式除以0报错
    st.session_state.u_sys_max = 0.0
    st.session_state.cos_phi1 = 0.50
    st.session_state.cos_phi2 = 0.90
    st.session_state.u_cap_n = 350.0
    st.session_state.q_unit = 0.0
    st.session_state.total_steps = 0
    st.rerun()

# 4. 界面样式设计
st.markdown("""
    <style>
    div[data-testid="stMetricContainer"] { background-color: #ffffff; border: 1px solid #e2e8f0; padding: 10px; border-radius: 4px; }
    .stNumberInput label { font-size: 0.85em; font-weight: 600; color: #475569; }
    h2, h5 { color: #1e293b; border-left: 4px solid #3b82f6; padding-left: 10px; }
    </style>
    """, unsafe_allow_html=True)

# 侧边栏操作
with st.sidebar:
    st.markdown("### 系统操作")
    # 这里是您要求的复位归零键
    if st.button("🔄 一键数据归零", use_container_width=True):
        reset_to_zero()
    st.divider()
    show_card = st.checkbox("🖼️ 开启截图分享模式")

st.markdown("<h2 style='text-align: center; border:none;'>矿热炉参数全自由推演一体化系统</h2>", unsafe_allow_html=True)
st.divider()

# 5. 数据初始化（首次运行默认显示 0）
if 'p_active' not in st.session_state:
    st.session_state.p_active = 0.0
    st.session_state.u_sys_common = 1.0 
    st.session_state.u_sys_max = 0.0    
    st.session_state.cos_phi1 = 0.50     
    st.session_state.cos_phi2 = 0.90     
    st.session_state.u_cap_n = 350.0     
    st.session_state.q_unit = 0.0       
    st.session_state.total_steps = 0    

# 6. 推演逻辑
def sync(trigger):
    # 计算有效容量
    t1 = math.tan(math.acos(st.session_state.cos_phi1))
    t2 = math.tan(math.acos(st.session_state.cos_phi2))
    q_eff_val = st.session_state.p_active * (t1 - t2)
    
    # 自动选型建议
    if trigger == "u_sys_max":
        if st.session_state.u_sys_max <= 280:
            st.session_state.u_cap_n, st.session_state.q_unit = 350.0, 70.0
        elif st.session_state.u_sys_max <= 315:
            st.session_state.u_cap_n, st.session_state.q_unit = 380.0, 84.0
        else:
            st.session_state.u_cap_n, st.session_state.q_unit = 400.0, 90.0

    # 安装容量换算
    if st.session_state.u_sys_common > 0:
        q_inst_calc = q_eff_val * 0.99 * (st.session_state.u_cap_n**2 / st.session_state.u_sys_common**2)
        q_step = st.session_state.q_unit * 6
        if q_step > 0:
            st.session_state.total_steps = math.ceil((q_inst_calc / 3) / q_step)

# 7. 页面布局
c1, c2, c3 = st.columns(3)
with c1:
    st.markdown("##### 基础运行参数")
    st.number_input("有功功率 (kW)", key="p_active", on_change=sync, args=("p_active",))
    st.number_input("系统常用电压 (V)", key="u_sys_common", on_change=sync, args=("u_sys_common",))
    st.number_input("二次最高电压 (V)", key="u_sys_max", on_change=sync, args=("u_sys_max",))
with c2:
    st.markdown("##### 功率因数与容量")
    st.slider("自然因数 cosφ1", 0.40, 0.90, key="cos_phi1", on_change=sync, args=("cos_phi1",))
    st.slider("目标因数 cosφ2", 0.80, 0.98, key="cos_phi2", on_change=sync, args=("cos_phi2",))
    t1 = math.tan(math.acos(st.session_state.cos_phi1))
    t2 = math.tan(math.acos(st.session_state.cos_phi2))
    current_q_eff = st.session_state.p_active * (t1 - t2)
    st.metric("演算有效总容量", f"{current_q_eff:.0f} kVar")
with c3:
    st.markdown("##### 硬件选型指标")
    st.number_input("电容器电压 (V)", key="u_cap_n", on_change=sync, args=("u_cap_n",))
    st.number_input("单台容量 (kVar)", key="q_unit", on_change=sync, args=("q_unit",))
    st.number_input("投切路数 (每相)", key="total_steps")

st.divider()

# 8. 核算结果
q_step_final = st.session_state.q_unit * 6
actual_total_q = q_step_final * st.session_state.total_steps * 3 
i_run = 0.0
if st.session_state.u_sys_common > 0:
    i_run = q_step_final / (math.sqrt(3) * st.session_state.u_sys_common / 1000)
load_pct = (i_run / 1800.0) * 100 

# 柜数偶数化
raw_cabs = math.ceil(st.session_state.total_steps / 6)
final_cabs = raw_cabs + (1 if raw_cabs % 2 != 0 else 0)

st.markdown("##### 物理配置与安全实时核算")
r1, r2, r3, r4 = st.columns(4)
r1.metric("实配安装总量", f"{actual_total_q:.0f} kVar")
r2.metric("建议柜数 (每相)", f"{final_cabs} 台")
r3.metric("支路运行电流", f"{i_run:.2f} A")
r4.metric("接触器负载率", f"{load_pct:.1f}%")

# 9. 截图简报卡片
if show_card:
    st.divider()
    card_html = f"""
    <div style="background: white; padding: 30px; border: 3px solid #3b82f6; border-radius: 8px; width: 850px; margin: auto;">
        <h2 style="text-align: center; color: #1e293b; border:none; margin-bottom: 20px;">矿热炉低压无功补偿技术建议简报</h2>
        <hr style="border: 0.5px solid #eee;">
        <div style="display: flex; justify-content: space-between; margin-top: 20px;">
            <div>
                <p><b>系统负荷：</b> {st.session_state.p_active} kW</p>
                <p><b>运行电压：</b> {st.session_state.u_sys_common} V</p>
                <p><b>功率因数：</b> {st.session_state.cos_phi1} → {st.session_state.cos_phi2}</p>
            </div>
            <div>
                <p><b>实配容量：</b> <span style="color: #2563eb; font-weight: bold;">{actual_total_q:.0f} kVar</span></p>
                <p><b>电容规格：</b> {st.session_state.u_cap_n}V / {st.session_state.q_unit}kVar</p>
                <p><b>柜体配置：</b> 每相 {final_cabs} 台 (总 {final_cabs*3} 台)</p>
            </div>
        </div>
        <p style="text-align: center; margin-top: 30px; font-weight: bold; color: #1e293b;">锦州世纪通力电气有限公司 技术部</p>
    </div>
    """
    st.markdown(card_html, unsafe_allow_html=True)
