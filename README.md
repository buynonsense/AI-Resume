# AI-Resume Streamlit - AI智能简历生成器

这是一个基于Streamlit框架开发的AI智能简历生成工具，旨在帮助用户快速、高效地创建专业简历。通过集成大型语言模型（LLM），本工具能够根据用户的个人信息和目标岗位要求，智能优化简历内容，并生成美观的HTML格式简历。

## 主要功能

- **模型配置**: 支持OpenAI兼容API和Ollama本地模型配置。
- **个人信息**: 填写基本信息、教育经历、证书奖项、技能等，支持照片上传与裁剪。
- **项目经验**: 灵活添加、管理项目经历，AI将根据输入优化项目描述。
- **求职目标**: 可选填目标岗位描述（JD），AI将根据JD定制简历内容。
- **简历生成**: 一键生成高质量HTML格式简历，并提供下载。

## 如何启动

请按照以下步骤在您的本地环境中运行此项目：

1.  **导航到项目目录**：
    ```bash
    cd C:\AI-Resume
    ```

2.  **安装依赖**：
    确保您已安装Python环境。然后安装项目所需的库：
    ```bash
    pip install -r requirements.txt
    ```

3.  **运行应用**：
    使用Streamlit命令启动应用程序：
    ```bash
    streamlit run app.py
    ```

    应用程序将在您的默认浏览器中自动打开，通常是 `http://localhost:8501`。

## 技术栈

-   **前端框架**: Streamlit
-   **AI集成**: OpenAI API 兼容接口, Ollama
-   **简历渲染**: Jinja2
-   **图片处理**: Pillow, streamlit-cropper

## 文件结构

```
AI-Resume/
├── app.py                      # Streamlit 应用主文件
├── resume_generator.py         # AI简历生成核心逻辑
├── requirements.txt            # 项目依赖库清单
├── README.md                   # 项目说明文件
├── .gitignore                  # Git忽略文件配置
├── aito_config.json            # (自动生成) 用户配置和数据持久化文件
└── templates/
    └── resume_template.html    # 简历HTML模板
```
