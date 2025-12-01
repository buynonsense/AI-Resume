import streamlit as st
import json
import os
import base64
from PIL import Image
from io import BytesIO
from resume_generator import ResumeGenerator
from streamlit_cropper import st_cropper

# 设置页面配置
st.set_page_config(
    page_title="AitoResume - 智能简历生成器",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# 初始化Session State
if 'config' not in st.session_state:
    st.session_state.config = {
        'provider': 'openai',
        'api_key': '',
        'model': '',
        'api_base': ''
    }

if 'profile' not in st.session_state:
    st.session_state.profile = {
        'name': '',
        'phone': '',
        'email': '',
        'birthday': '',
        'edu_level': '',
        'education': '',
        'certificates': '',
        'skills': '',
        'self_evaluation': '',
        'github': '',
        'blog': ''
    }

if 'projects' not in st.session_state:
    st.session_state.projects = []

if 'work_experiences' not in st.session_state:
    st.session_state.work_experiences = []

if 'photo_data' not in st.session_state:
    st.session_state.photo_data = None

if 'resume_content' not in st.session_state:
    st.session_state.resume_content = None



# 侧边栏导航
st.sidebar.title("🚀 AitoResume")

# 模板选择
st.sidebar.subheader("🎨 简历主题")
template_options = {
    "modern": "经典商务 (Modern Professional)",
    "geek": "极客暗黑 (Cyberpunk Geek)",
    "swiss": "瑞士极简 (Swiss Design)",
    "timeline": "创意时间轴 (Creative Timeline)",
    "bubble": "灵动气泡 (Soft Bubble)"
}
selected_template_key = st.sidebar.selectbox(
    "选择模板",
    options=list(template_options.keys()),
    format_func=lambda x: template_options[x]
)

# 预览区域
st.sidebar.markdown("### 👁️ 主题预览")

preview_styles = {
    "modern": """
        <div style='background: white; color: #333; padding: 10px; border-left: 5px solid #2c3e50; font-family: sans-serif; border-radius: 4px; box-shadow: 0 2px 4px rgba(0,0,0,0.1);'>
            <div style='font-size: 14px; font-weight: bold; color: #2c3e50;'>张三</div>
            <div style='font-size: 10px; color: #666;'>产品经理 | 北京</div>
            <hr style='margin: 5px 0; border-top: 1px solid #eee;'>
            <div style='font-size: 10px;'>• 经典商务风格<br>• 适合大多数行业<br>• 蓝灰配色，稳重专业</div>
        </div>
    """,
    "geek": """
        <div style='background: #0d1117; color: #00ff41; padding: 10px; font-family: "Courier New", monospace; border: 1px solid #00ff41; border-radius: 4px; box-shadow: 0 0 10px rgba(0, 255, 65, 0.2);'>
            <div style='font-size: 14px; font-weight: bold;'>root@RESUME:~#</div>
            <div style='font-size: 10px; opacity: 0.8;'>$ ./show_profile.sh</div>
            <div style='font-size: 10px; margin-top: 5px;'>
            > 极客终端风格<br>
            > 适合程序员/黑客<br>
            > 纯黑背景，荧光绿字
            </div>
        </div>
    """,
    "swiss": """
        <div style='background: #fff; color: #000; padding: 10px; font-family: Helvetica, Arial, sans-serif; border: 2px solid #000;'>
            <div style='font-size: 18px; font-weight: 900; letter-spacing: -1px; line-height: 1;'>ZHANG<br>SAN</div>
            <div style='margin-top: 10px; border-top: 2px solid #000; padding-top: 5px; font-size: 10px; font-weight: bold;'>
            瑞士国际主义风格<br>
            强网格 / 大字体 / 极简
            </div>
        </div>
    """,
    "timeline": """
        <div style='background: #f8f9fa; color: #333; padding: 10px; font-family: sans-serif; border-radius: 4px; border: 1px solid #ddd;'>
            <div style='border-left: 2px solid #3498db; padding-left: 10px; margin-left: 5px;'>
                <div style='font-size: 12px; font-weight: bold; color: #3498db;'>2023 - 至今</div>
                <div style='font-size: 10px;'>高级工程师</div>
            </div>
            <div style='border-left: 2px solid #ddd; padding-left: 10px; margin-left: 5px; margin-top: 5px;'>
                <div style='font-size: 12px; font-weight: bold; color: #666;'>2020 - 2023</div>
                <div style='font-size: 10px;'>初级工程师</div>
            </div>
            <div style='font-size: 10px; margin-top: 8px; color: #666;'>• 强调时间线<br>• 适合经历丰富者</div>
        </div>
    """,
    "bubble": """
        <div style='background: #dfe6e9; color: #2d3436; padding: 10px; font-family: "Open Sans", sans-serif; border-radius: 10px;'>
            <div style='background: white; padding: 8px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05); margin-bottom: 8px;'>
                <div style='font-size: 14px; font-weight: 800; color: #6c5ce7;'>张三</div>
                <div style='font-size: 10px; color: #636e72;'>UI设计师</div>
            </div>
            <div style='background: white; padding: 8px; border-radius: 10px; box-shadow: 0 4px 6px rgba(0,0,0,0.05);'>
                <span style='background: #a29bfe; color: white; padding: 2px 6px; border-radius: 8px; font-size: 8px;'>SKILL</span>
                <div style='font-size: 10px; margin-top: 4px;'>• 气泡卡片风格<br>• 柔和配色 / 圆角</div>
            </div>
        </div>
    """
}

st.sidebar.markdown(preview_styles.get(selected_template_key, ""), unsafe_allow_html=True)

st.sidebar.markdown("---")
page = st.sidebar.radio("导航", ["1. 模型配置", "2. 个人信息", "3. 工作经历", "4. 项目经验", "5. 求职目标 & 生成"])

# 样式注入
st.markdown("""
<style>
    /* 全局背景和文字颜色 */
    .stApp {
        background-color: #f0f2f5; /* Light background */
        color: #31333F; /* Dark text */
    }
    
    /* 顶部导航栏亚克力透明效果 */
    header[data-testid="stHeader"] {
        background: rgba(255, 255, 255, 0.3) !important;
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border-bottom: 1px solid rgba(255, 255, 255, 0.2);
    }

    /* 强制更改 Streamlit 原生组件的文字颜色 */
    .stMarkdown, .stText, p, label {
        color: #31333F !important;
    }

    .main-header {
        color: #154c79;
        font-family: 'Microsoft YaHei', sans-serif;
    }
    
    /* 按钮样式 */
    .stButton>button {
        background-color: #154c79;
        color: #ffffff;
        border-radius: 8px;
        border: none;
    }
    .stButton>button:hover {
        background-color: #103a5e;
        border-color: #103a5e;
    }
    
    /* 输入框样式适配 */
    div[data-testid*="stTextInput"] > div > div > input,
    div[data-testid*="stTextArea"] > div > textarea,
    div[data-testid*="stSelectbox"] > div > div > div[data-baseweb="select"] {
        border: 1px solid #d1d5db;
        border-radius: 5px;
        background-color: #f9fafb;
        color: #31333F; 
        padding: 0.75rem 1rem;
        transition: all 0.2s ease-in-out;
    }

    /* 焦点样式 */
    div[data-testid*="stTextInput"] > div > div > input:focus,
    div[data-testid*="stTextArea"] > div > textarea:focus,
    div[data-testid*="stSelectbox"] > div > div > div[data-baseweb="select"]:focus-within {
        border-color: #06b6d4; 
        box-shadow: 0 0 0 1px #06b6d4;
    }

    /* 占位符颜色 */
    ::placeholder {
        color: #94a3b8;
        opacity: 1;
    }
    
    /* Expander 样式调整 */
    .streamlit-expanderHeader {
        background-color: #ffffff;
        color: #31333F;
    }
    
    .streamlit-expanderContent {
        background-color: #f0f2f5;
        color: #31333F;
    }

</style>
""", unsafe_allow_html=True)

# 保存配置到本地文件的简单实现
CONFIG_FILE = 'aito_config.json'

def load_local_config():
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
                st.session_state.config.update(data.get('config', {}))
                st.session_state.profile.update(data.get('profile', {}))
                st.session_state.projects = data.get('projects', [])
                st.session_state.work_experiences = data.get('work_experiences', [])
                # 加载照片数据
                if 'photo_data' in data:
                    st.session_state.photo_data = data['photo_data']
        except Exception as e:
            st.error(f"加载配置失败: {e}")

def save_local_config():
    data = {
        'config': st.session_state.config,
        'profile': st.session_state.profile,
        'projects': st.session_state.projects,
        'work_experiences': st.session_state.work_experiences,
        'photo_data': st.session_state.photo_data
    }
    try:
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        st.toast("配置已保存！", icon="💾")
    except Exception as e:
        st.error(f"保存配置失败: {e}")

# 加载一次配置
if 'loaded' not in st.session_state:
    load_local_config()
    st.session_state.loaded = True

def get_personal_info_from_state():
    return {
        'name': st.session_state.profile['name'],
        'phone': st.session_state.profile['phone'],
        'email': st.session_state.profile['email'],
        'birthday': st.session_state.profile['birthday'],
        'education_level': st.session_state.profile['edu_level'],
        'education': st.session_state.profile['education'],
        'certificates': st.session_state.profile['certificates'],
        'manual_skills': st.session_state.profile['skills'],
        'self_evaluation': st.session_state.profile['self_evaluation'],
        'work_experiences': [
            {
                'company': w['company'],
                'role': w['role'],
                'time_period': w['time'],
                'description': w['description']
            }
            for w in st.session_state.work_experiences
        ],
        'projects': [
            {
                'name': p['name'], 
                'time_period': p['time'], 
                'url': p.get('url', ''), 
                'description': p['description']
            }
            for p in st.session_state.projects
        ],
        'github_url': st.session_state.profile['github'],
        'blog_url': st.session_state.profile['blog'],
        'profiles': []
    }

# --- 页面逻辑 ---

if page == "1. 模型配置":
    st.title("⚙️ 模型配置")
    st.markdown("配置您的AI助手，建议使用 GPT-5 或同等水平模型。")
    
    col1, col2 = st.columns(2)
    
    with col1:
        provider = st.selectbox("AI 提供商 (必选)", ["openai", "ollama"], 
                              index=0 if st.session_state.config['provider'] == 'openai' else 1)
        st.session_state.config['provider'] = provider
        
        model = st.text_input("模型名称 (必填)", value=st.session_state.config['model'], placeholder="例如: gpt-5")
        st.session_state.config['model'] = model

    with col2:
        if provider == 'openai':
            api_key = st.text_input("API Key (必填)", value=st.session_state.config['api_key'], type="password")
            st.session_state.config['api_key'] = api_key
            
            api_base = st.text_input("API Base URL (可选)", value=st.session_state.config['api_base'], placeholder="https://api.openai.com/v1")
            st.session_state.config['api_base'] = api_base
    
    if st.button("保存配置"):
        save_local_config()

elif page == "2. 个人信息":
    st.title("👤 个人信息")
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("### 照片上传 (可选)")
        uploaded_file = st.file_uploader("选择照片", type=['jpg', 'png', 'jpeg'])
        
        if uploaded_file:
            # 简单的裁剪逻辑 - 使用 streamlit-cropper
            st.write("调整照片 (裁剪框可拖动)")
            image = Image.open(uploaded_file)
            
            # 修复：限制图片最大宽度，防止大图撑破布局
            # 简历照片不需要太高分辨率，400px宽度足够清晰且能适配侧边栏
            max_width = 400
            if image.width > max_width:
                ratio = max_width / image.width
                new_height = int(image.height * ratio)
                image = image.resize((max_width, new_height))

            # 裁剪比例 3:4
            cropped_img = st_cropper(image, aspect_ratio=(3, 4), box_color='#06b6d4', key="cropper")
            
            if cropped_img:
                st.image(cropped_img, caption="预览结果", width=150)
                # Convert to base64 for backend
                buffered = BytesIO()
                cropped_img.save(buffered, format="JPEG")
                img_str = base64.b64encode(buffered.getvalue()).decode()
                st.session_state.photo_data = f"data:image/jpeg;base64,{img_str}"
        
        elif st.session_state.photo_data:
            st.write("已保存的照片:")
            st.image(st.session_state.photo_data, width=150)
            if st.button("🗑️ 清除照片"):
                st.session_state.photo_data = None
                save_local_config()
                st.rerun()

    with col2:
        st.session_state.profile['name'] = st.text_input("姓名 (必填)", st.session_state.profile['name'])
        
        c1, c2 = st.columns(2)
        with c1:
            st.session_state.profile['phone'] = st.text_input("电话 (必填)", st.session_state.profile['phone'])
            st.session_state.profile['birthday'] = st.text_input("出生日期 (必填)", st.session_state.profile['birthday'], placeholder="YYYY-MM")
        with c2:
            st.session_state.profile['email'] = st.text_input("邮箱 (必填)", st.session_state.profile['email'])
            st.session_state.profile['edu_level'] = st.text_input("最高学历 (必填)", st.session_state.profile['edu_level'])

        st.markdown("### 详细信息")
        st.session_state.profile['education'] = st.text_area("教育经历 (必填)", st.session_state.profile['education'], 
            placeholder="例如：\n北京大学 计算机科学 硕士 2020-2023\nAI会自动解析。" 
        )
            
        st.session_state.profile['certificates'] = st.text_area("证书与奖项 (可选)", st.session_state.profile['certificates'], 
            placeholder="例如：\n英语六级 2021年 550分\nPMP证书 2022年")
            
        st.session_state.profile['skills'] = st.text_area("技术栈 (可选 - 手动补充)", st.session_state.profile['skills'], 
            placeholder="Java, Python, Vue.js...")

        st.session_state.profile['self_evaluation'] = st.text_area("自我评价 (可选)", st.session_state.profile['self_evaluation'], 
            placeholder="如果不填，AI将根据您的经历自动生成。如果填写，AI将基于您的内容进行润色。")
            
        c3, c4 = st.columns(2)
        with c3:
            st.session_state.profile['github'] = st.text_input("GitHub URL (可选)", st.session_state.profile['github'])
        with c4:
            st.session_state.profile['blog'] = st.text_input("个人博客 URL (可选)", st.session_state.profile['blog'])

    if st.button("保存个人信息"):
        save_local_config()

elif page == "3. 工作经历":
    st.title("🏢 工作经历")
    
    # 定义回调函数
    def add_work_exp_callback():
        if st.session_state.new_work_company and st.session_state.new_work_role:
            st.session_state.work_experiences.append({
                'company': st.session_state.new_work_company,
                'role': st.session_state.new_work_role,
                'time': st.session_state.new_work_time,
                'description': st.session_state.new_work_desc
            })
            save_local_config()
            
            # 清空输入框
            st.session_state.new_work_company = ""
            st.session_state.new_work_role = ""
            st.session_state.new_work_time = ""
            st.session_state.new_work_desc = ""
            
            st.toast("工作经历已添加！", icon="✅")

    # 添加新工作经历
    with st.expander("➕ 添加新工作经历", expanded=True):
        col_new1, col_new2 = st.columns([3, 1])
        st.text_input("公司名称 (必填)", key="new_work_company")
        st.text_input("职位 (必填)", key="new_work_role")
        st.text_input("时间段 (必填)", key="new_work_time", placeholder="例如: 2021.06 - 至今")
        st.text_area("工作内容描述 (必填)", key="new_work_desc", placeholder="描述你的主要职责、成就和技术栈...")
        
        st.button("添加工作经历", on_click=add_work_exp_callback)

    st.markdown("### 已添加工作经历")
    if not st.session_state.work_experiences:
        st.info("暂无工作经历，请在上方添加。")
    
    # 使用索引遍历，以便进行移动操作
    for i in range(len(st.session_state.work_experiences)):
        work = st.session_state.work_experiences[i]
        
        c1, c2, c3, c4 = st.columns([6, 1, 1, 1])
        
        with c1:
            with st.expander(f"{i+1}. {work['company']} - {work['role']} ({work['time']})", expanded=False):
                st.markdown("**工作内容描述:**")
                st.text(work['description'])
        
        with c2:
            if i > 0:
                if st.button("⬆️", key=f"up_work_{i}", help="上移"):
                    st.session_state.work_experiences[i], st.session_state.work_experiences[i-1] = st.session_state.work_experiences[i-1], st.session_state.work_experiences[i]
                    save_local_config()
                    st.rerun()
        
        with c3:
            if i < len(st.session_state.work_experiences) - 1:
                if st.button("⬇️", key=f"down_work_{i}", help="下移"):
                    st.session_state.work_experiences[i], st.session_state.work_experiences[i+1] = st.session_state.work_experiences[i+1], st.session_state.work_experiences[i]
                    save_local_config()
                    st.rerun()
        
        with c4:
            if st.button("🗑️", key=f"del_work_{i}", help="删除"):
                st.session_state.work_experiences.pop(i)
                save_local_config()
                st.rerun()

elif page == "4. 项目经验":
    st.title("💼 项目经验")
    
    # 定义回调函数
    def add_project_callback():
        if st.session_state.new_proj_name:
            st.session_state.projects.append({
                'name': st.session_state.new_proj_name,
                'time': st.session_state.new_proj_time,
                'url': st.session_state.new_proj_link,
                'description': st.session_state.new_proj_desc
            })
            save_local_config()
            
            # 清空输入框
            st.session_state.new_proj_name = ""
            st.session_state.new_proj_time = ""
            st.session_state.new_proj_link = ""
            st.session_state.new_proj_desc = ""
            
            st.toast("项目已添加！", icon="✅")

    # 添加新项目
    with st.expander("➕ 添加新项目", expanded=True):
        col_new1, col_new2 = st.columns([3, 1])
        st.text_input("项目名称 (必填)", key="new_proj_name")
        st.text_input("时间段 (必填)", key="new_proj_time")
        st.text_input("项目链接 (可选)", key="new_proj_link", placeholder="例如: https://github.com/username/project")
        st.text_area("项目描述 (必填)", key="new_proj_desc", placeholder="描述项目的背景、职责和成果...")
        
        st.button("添加项目", on_click=add_project_callback)

    st.markdown("### 已添加项目")
    if not st.session_state.projects:
        st.info("暂无项目，请在上方添加。")
    
    for i in range(len(st.session_state.projects)):
        proj = st.session_state.projects[i]
        
        c1, c2, c3, c4 = st.columns([6, 1, 1, 1])
        
        with c1:
            with st.expander(f"{i+1}. {proj['name']} ({proj['time']})", expanded=False):
                if proj.get('url'):
                    st.caption(f"🔗 {proj['url']}")
                st.markdown("**项目描述:**")
                st.text(proj['description'])
        
        with c2:
            if i > 0:
                if st.button("⬆️", key=f"up_proj_{i}", help="上移"):
                    st.session_state.projects[i], st.session_state.projects[i-1] = st.session_state.projects[i-1], st.session_state.projects[i]
                    save_local_config()
                    st.rerun()
        
        with c3:
            if i < len(st.session_state.projects) - 1:
                if st.button("⬇️", key=f"down_proj_{i}", help="下移"):
                    st.session_state.projects[i], st.session_state.projects[i+1] = st.session_state.projects[i+1], st.session_state.projects[i]
                    save_local_config()
                    st.rerun()
        
        with c4:
            if st.button("🗑️", key=f"del_proj_{i}", help="删除"):
                st.session_state.projects.pop(i)
                save_local_config()
                st.rerun()

elif page == "5. 求职目标 & 生成":
    st.title("🎯 求职目标 & 生成")
    
    jd = st.text_area("目标岗位描述 (JD) - [可选]", height=300, 
        placeholder="请直接粘贴JD全文。如果不填，将生成通用简历。" 
    )
    
    # Generate Content Button
    if st.button("✨ 生成/更新简历内容", type="primary"):
        if not st.session_state.config['model']:
            st.error("请先在'模型配置'中填写模型名称！")
        else:
            with st.status("AI正在启动...", expanded=True) as status:
                try:
                    personal_info = get_personal_info_from_state()
                    
                    ai_config = {
                        'provider': st.session_state.config['provider'],
                        'model': st.session_state.config['model'],
                        'api_key': st.session_state.config['api_key'],
                        'api_base': st.session_state.config['api_base']
                    }
                    
                    # Init generator just for content generation
                    generator = ResumeGenerator(personal_info, ai_config)
                    
                    def update_progress(msg):
                        status.write(msg)
                        status.update(label=msg)
                    
                    # Generate and store content
                    content = generator.generate_resume_content(jd, status_callback=update_progress)
                    
                    # Final step indication
                    status.write("正在构建简历HTML...")
                    status.update(label="正在构建简历HTML...")
                    
                    st.session_state.resume_content = content
                    
                    status.update(label="简历内容生成完成！", state="complete", expanded=False)
                    st.toast("简历内容已生成！请在下方预览。", icon="🎉")
                    
                except Exception as e:
                    status.update(label="生成失败", state="error")
                    st.error(f"生成失败: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())

    # Rendering Section (Visible if content exists)
    if st.session_state.resume_content:
        st.divider()
        st.subheader(f"🎨 简历预览 ({template_options[selected_template_key]})")
        
        try:
            # Prepare for rendering
            personal_info = get_personal_info_from_state()
            output_dir = os.path.join(os.getcwd(), "generated_resumes")
            
            # We need a generator instance to call render_resume
            # Note: We don't need AI config here, just the personal info and output dir
            generator = ResumeGenerator(
                personal_info=personal_info,
                template_name=selected_template_key,
                output_dir=output_dir
            )
            
            # Render
            file_path = generator.render_resume(
                st.session_state.resume_content, 
                selected_template_key, 
                uploaded_photo=st.session_state.photo_data
            )
            
            st.session_state.generated_html_path = file_path
            
            # Download Button
            with open(file_path, "rb") as f:
                st.download_button(
                    label="📥 下载 HTML 简历",
                    data=f,
                    file_name=os.path.basename(file_path),
                    mime="text/html"
                )
            
            st.markdown(f"**文件路径**: `{file_path}`")
            
            # PDF Export
            st.markdown("### 📄 导出为 PDF")
            col_pdf1, col_pdf2 = st.columns([3, 1])
            pdf_name = col_pdf1.text_input("PDF文件名", value="我的简历.pdf", placeholder="例如: 张三_Java工程师.pdf")
            if not pdf_name.lower().endswith('.pdf'):
                pdf_name += ".pdf"
                
            if col_pdf2.button("🚀 导出 PDF"):
                with st.spinner("正在调用浏览器打印 PDF..."):
                    try:
                        pdf_path = os.path.join(output_dir, pdf_name)
                        generator.export_to_pdf(file_path, pdf_path)
                        st.success(f"PDF 导出成功！")
                        with open(pdf_path, "rb") as f:
                            st.download_button(
                                label="📥 下载 PDF 文件",
                                data=f,
                                file_name=pdf_name,
                                mime="application/pdf"
                            )
                    except Exception as e:
                        st.error(f"导出失败: {str(e)}")
                        st.info("提示: 此功能需要您的电脑上安装有 Chrome 或 Edge 浏览器。")
                        
        except Exception as e:
            st.error(f"渲染失败: {str(e)}")
            import traceback
            st.code(traceback.format_exc())

# Footer
st.markdown("---")
st.caption("© 2025 AitoResume Streamlit Edition")
