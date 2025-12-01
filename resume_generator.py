import yaml
import os
import argparse
from datetime import datetime
import dotenv
import requests
import json
import re
import base64
from PIL import Image
from jinja2 import Template
from io import BytesIO

class ResumeGenerator:
    def __init__(self, personal_info=None, ai_config=None, 
                template_name='modern',
                output_dir=None):
        """初始化简历生成器"""
        # 如果没有传入配置，使用默认值（向后兼容）
        if ai_config:
            self.api_provider = ai_config.get('provider', 'openai').lower()
            self.api_key = ai_config.get('api_key', '')
            self.model = ai_config.get('model', '')
            self.api_base = ai_config.get('api_base', '')
        else:
            # 向后兼容：从.env加载
            dotenv.load_dotenv()
            self.api_provider = os.getenv('AI_PROVIDER', 'openai').lower()
            self.api_key = os.getenv('AI_API_KEY')
            self.model = os.getenv('AI_MODEL')
            self.api_base = os.getenv('AI_API_BASE')
        
        # Ollama和OpenAI配置分开处理
        if self.api_provider == 'openai':
            print(f"使用API提供商: OpenAI兼容")
            print(f"API基础URL: {self.api_base}")
        else:  # ollama
            # Ollama不使用api_base
            self.api_base = None
            print(f"使用API提供商: Ollama")
            print(f"使用模型: {self.model}")
        
        # 如果没有传入personal_info，从yaml加载（向后兼容）
        if personal_info:
            self.personal_info = personal_info
        else:
            if os.path.exists('personal_info.yaml'):
                with open('personal_info.yaml', 'r', encoding='utf-8') as f:
                    self.personal_info = yaml.safe_load(f)
            else:
                 self.personal_info = {}

        
        # 模板映射
        template_map = {
            'modern': 'templates/resume_template.html',
            'geek': 'templates/resume_geek.html',
            'swiss': 'templates/resume_swiss.html',
            'timeline': 'templates/resume_timeline.html',
            'bubble': 'templates/resume_bubble.html'
        }
        
        # 获取模板路径，默认为 modern
        # 如果传入的是路径（包含/或\），则直接使用，否则查表
        if '/' in template_name or '\\' in template_name:
            template_path = template_name
        else:
            template_path = template_map.get(template_name, template_map['modern'])

        # 加载HTML模板
        # Streamlit execution path might be different, so we use absolute path relative to this file
        base_dir = os.path.dirname(os.path.abspath(__file__))
        template_full_path = os.path.join(base_dir, template_path)
        
        with open(template_full_path, 'r', encoding='utf-8') as f:
            self.template_html = f.read()
            
        # 创建Jinja2模板
        self.template = Template(self.template_html)
        
        # 设置输出目录
        if output_dir:
            self.output_dir = output_dir
        else:
            self.output_dir = os.path.join(base_dir, "output")
        
        # 确保输出目录存在
        os.makedirs(self.output_dir, exist_ok=True)
    
    def call_ai_api(self, messages, temperature=0.7):
        """根据配置调用不同的AI API"""
        if self.api_provider == 'ollama':
            return self._call_ollama_api(messages, temperature)
        else:
            return self._call_openai_compatible_api(messages, temperature)

    def _call_openai_compatible_api(self, messages, temperature=0.7):
        """调用兼容OpenAI格式的API"""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}"
        }
        
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature
        }
        
        response = requests.post(
            f"{self.api_base}/chat/completions", 
            headers=headers,
            data=json.dumps(payload)
        )
        
        if response.status_code != 200:
            raise Exception(f"API调用失败: {response.text}")
        
        return response.json()

    def _call_ollama_api(self, messages, temperature=0.7):
        """调用Ollama API"""
        headers = {
            "Content-Type": "application/json"
        }
        
        # 转换消息格式为Ollama格式
        prompt = self._convert_messages_to_ollama_format(messages)
        
        payload = {
            "model": self.model,
            "prompt": prompt,
            "temperature": temperature,
            "stream": False
        }
        
        # 明确指定完整URL（不依赖self.api_base）
        api_url = f"http://localhost:11434/api/generate"
        
        print(f"正在调用Ollama API: {api_url}")
        print(f"请求数据: {payload}")
        
        try:
            response = requests.post(
                api_url,
                headers=headers,
                json=payload  # 使用json参数代替data，处理序列化
            )
            
            print(f"响应状态码: {response.status_code}")
            if response.status_code != 200:
                print(f"错误详情: {response.text}")
                raise Exception(f"Ollama API调用失败: {response.text}")
            
            # 转换Ollama返回格式为OpenAI格式以保持一致性
            result = response.json()
            return {
                "choices": [{
                    "message": {
                        "content": result.get('response', '')
                    }
                }]
            }
        except Exception as e:
            print(f"API调用异常: {str(e)}")
            raise e

    def _convert_messages_to_ollama_format(self, messages):
        """将OpenAI格式的消息转换为Ollama格式的提示"""
        prompt = ""
        for msg in messages:
            role = msg.get('role', '')
            content = msg.get('content', '')
            
            if role == 'system':
                prompt += f"<system>\n{content}\n</system>\n\n"
            elif role == 'user':
                prompt += f"<human>\n{content}\n</human>\n\n"
            elif role == 'assistant':
                prompt += f"<assistant>\n{content}\n</assistant>\n\n"
        
        # 添加最后的助手标记，表示等待模型回复
        prompt += "<assistant>\n"
        return prompt
    
    def parse_raw_data(self):
        """如果教育经历 or 证书是纯文本，调用AI解析为结构化数据"""
        
        # 1. 解析教育经历
        edu_raw = self.personal_info.get('education', '')
        if isinstance(edu_raw, str) and edu_raw.strip():
            print("正在解析原始教育经历文本...")
            prompt = f"""
            请将以下教育经历文本解析为JSON数组。
            文本内容:
            {edu_raw}
            
            输出要求:
            1. 返回一个JSON列表
            2. 每个对象包含: "institution" (学校), "degree" (学位/专业), "time_period" (时间段), "gpa" (可选)
            3. 如果信息不完整，尽力提取并填入合理字段
            4. 只返回纯JSON，不要Markdown标记
            """
            
            try:
                messages = [
                    {"role": "system", "content": "你是一个数据提取助手。只返回JSON数据。"},
                    {"role": "user", "content": prompt}
                ]
                response = self.call_ai_api(messages, temperature=0.1)
                content = response['choices'][0]['message']['content'].strip()
                content = re.sub(r'^```json\s*', '', content)
                content = re.sub(r'\s*```$', '', content)
                self.personal_info['education'] = json.loads(content)
            except Exception as e:
                print(f"解析教育经历失败，保留原文: {e}")
                # 构造一个包含原始文本的伪对象，避免模板报错
                self.personal_info['education'] = [{
                    "institution": "教育经历",
                    "degree": edu_raw,
                    "time_period": "", 
                    "gpa": ""
                }]

        # 2. 解析证书
        cert_raw = self.personal_info.get('certificates', '')
        if isinstance(cert_raw, str) and cert_raw.strip():
            print("正在解析原始证书文本...")
            prompt = f"""
            请将以下证书/奖项文本解析为JSON数组。
            文本内容:
            {cert_raw}
            
            输出要求:
            1. 返回一个JSON列表
            2. 每个对象包含: "name" (证书名), "date" (时间), "score" (分数/备注，可选)
            3. 只返回纯JSON，不要Markdown标记
            """
            
            try:
                messages = [
                    {"role": "system", "content": "你是一个数据提取助手。只返回JSON数据。"},
                    {"role": "user", "content": prompt}
                ]
                response = self.call_ai_api(messages, temperature=0.1)
                content = response['choices'][0]['message']['content'].strip()
                content = re.sub(r'^```json\s*', '', content)
                content = re.sub(r'\s*```$', '', content)
                self.personal_info['certificates'] = json.loads(content)
            except Exception as e:
                print(f"解析证书失败，保留原文: {e}")
                self.personal_info['certificates'] = []

    def generate_job_specific_content(self, job_description):
        """使用AI生成与岗位相关的简历内容"""
        
        # 获取用户输入的自我评价（如果有）
        user_self_eval = self.personal_info.get('self_evaluation', '')
        
        # 根据是否有岗位描述调整提示词
        if job_description and job_description.strip():
            prompt = f"""
            请你作为一位专业的职业顾问，根据以下个人背景和岗位描述，直接生成匹配的简历内容，不要有任何多余的寒暄、解释或代码块标记。
            
            ## 个人背景
            教育经历: {self.personal_info['education']}
            证书: {self.personal_info['certificates']}
            用户提供的自我评价草稿: {user_self_eval}
            
            ## 目标岗位描述 (JD)
            {job_description}
            
            请直接输出以下JSON格式内容，不要包含Markdown代码块标记（如```json），不要有任何前言后语：
            {{
            "求职意向": "职位、工作地点、薪资范围 (根据JD推断，如无法推断则给出通用方向)",
            "主修课程": "课程1, 课程2, 课程3...", // 纯文本，逗号分隔，无HTML标签，单行
            "掌握技能": "<div class='skill-item'>技能1</div><div class='skill-item'>技能2</div>...", // HTML格式的技能标签
            "自我评价": "<p>评价段落1</p><p>评价段落2</p>..." // HTML格式的自我评价，左对齐，无缩进。如果用户提供了自我评价草稿，请基于草稿进行润色和优化，使其更匹配岗位；如果未提供，则根据背景自动生成。
            }}
            """
        else:
            # 没有岗位描述时，生成通用的简历内容
            prompt = f"""
            请你作为一位专业的职业顾问，根据以下个人背景，直接生成一份专业的通用简历内容，不要有任何多余的寒暄、解释或代码块标记。
            
            ## 个人背景
            教育经历: {self.personal_info['education']}
            证书: {self.personal_info['certificates']}
            用户提供的自我评价草稿: {user_self_eval}
            
            请直接输出以下JSON格式内容，不要包含Markdown代码块标记（如```json），不要有任何前言后语：
            {{
            "求职意向": "待定 / 通用方向",
            "主修课程": "课程1, 课程2, 课程3...", // 纯文本，逗号分隔，无HTML标签，单行
            "掌握技能": "<div class='skill-item'>技能1</div><div class='skill-item'>技能2</div>...", // HTML格式的技能标签
            "自我评价": "<p>评价段落1</p><p>评价段落2</p>..." // HTML格式的自我评价，总结个人优势，专业自信，左对齐，无缩进。如果用户提供了自我评价草稿，请基于草稿进行润色；如果未提供，则根据背景自动生成。
            }}
            """
        
        messages = [
            {"role": "system", "content": "你是一位专业的职业顾问，擅长针对特定岗位优化简历内容。你的任务是直接、简洁地输出所需JSON内容，绝不包含任何前言、后语或Markdown代码块标记。"},
            {"role": "user", "content": prompt}
        ]
        
        response = self.call_ai_api(messages, temperature=0.7)
        content = response['choices'][0]['message']['content'].strip()
        
        # 清理可能的代码块标记
        content = re.sub(r'^```json\s*', '', content)
        content = re.sub(r'\s*```$', '', content)
        
        try:
            # 尝试用json解析而不是yaml
            return json.loads(content)
        except Exception as e:
            print(f"解析AI响应失败: {e}")
            print(f"原始响应: {content}")
            # 返回一个简单的默认结构
            return {
                "求职意向": "待定",
                "主修课程": "",
                "掌握技能": "",
                "自我评价": "<p>热爱技术，期待加入。</p>"
            }
    
    def enhance_project_experience(self, job_description):
        """基于已有项目经验和岗位描述，增强项目经验部分"""
        
        projects = self.personal_info.get('projects', [])
        enhanced_projects = []
        
        for project in projects:
            # 根据是否有岗位描述调整提示词
            if job_description and job_description.strip():
                prompt = f"""
                请你作为一位资深简历编辑，根据以下项目经验和目标岗位描述，直接提供优化后的项目描述（HTML格式），不要有任何多余的寒暄、解释或代码块标记。
                
                ## 原始项目描述
                项目名称: {project['name']}
                时间: {project['time_period']}
                描述: {project['description']}
                
                ## 目标岗位
                {job_description}
                
                请直接输出HTML格式的优化后的项目描述，不要包含Markdown代码块标记（如```html），不要有任何前言后语：
                1. 项目名称和时间已在简历其他部分显示，请勿在描述中重复。
                2. **核心原则**：极端精简，干货满满。只写技术难点、解决方案和量化成果。
                3. **风格要求**：拒绝长篇大论，使用简练的“动词+名词”结构。
                4. **格式强制**：必须使用无序列表 `<ul><li>` 格式，每点内容控制在一行内。
                5. 字数控制在100-200字之间。
                6. 不要使用任何缩进样式，保持左对齐。
                """
            else:
                # 没有岗位描述时，生成通用的项目描述优化
                prompt = f"""
                请你作为一位资深简历编辑，根据以下项目经验，直接提供润色和优化后的项目描述（HTML格式），不要有任何多余的寒暄、解释或代码块标记。
                
                ## 原始项目描述
                项目名称: {project['name']}
                时间: {project['time_period']}
                描述: {project['description']}
                
                请直接输出HTML格式的优化后的项目描述，不要包含Markdown代码块标记（如```html），不要有任何前言后语：
                1. 项目名称和时间已在简历其他部分显示，请勿在描述中重复。
                2. **核心原则**：极端精简，干货满满。只写技术难点、解决方案和量化成果。
                3. **风格要求**：拒绝长篇大论，使用简练的“动词+名词”结构。
                4. **格式强制**：必须使用无序列表 `<ul><li>` 格式，每点内容控制在一行内。
                5. 字数控制在100-200字之间。
                6. 不要使用任何缩进样式，保持左对齐。
                """
            
            messages = [
                {"role": "system", "content": "你是一位资深简历编辑，擅长用简洁有力的语言描述技术项目。你的任务是直接、简洁地输出所需HTML内容，绝不包含任何前言、后语或Markdown代码块标记。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.call_ai_api(messages, temperature=0.7)
            
            content = response['choices'][0]['message']['content'].strip()
            # 清理可能的标记
            content = re.sub(r'^```html\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
            
            # 确保描述内容有HTML标签，如果没有，添加<p>标签
            if not content.strip().startswith("<"):
                content = f"<p>{content}</p>"
            
            enhanced_projects.append({
                'name': project['name'],
                'time_period': project['time_period'],
                'url': project.get('url', ''),
                'description': content
            })
            
        return enhanced_projects

    def enhance_work_experience(self, job_description):
        """基于已有工作经验和岗位描述，增强工作经验部分"""
        
        works = self.personal_info.get('work_experiences', [])
        enhanced_works = []
        
        for work in works:
            # 根据是否有岗位描述调整提示词
            if job_description and job_description.strip():
                prompt = f"""
                请你作为一位资深简历编辑，根据以下工作经历和目标岗位描述，直接提供优化后的工作内容描述（HTML格式），不要有任何多余的寒暄、解释或代码块标记。
                
                ## 原始工作经历
                公司: {work['company']}
                职位: {work['role']}
                时间: {work['time_period']}
                描述: {work['description']}
                
                ## 目标岗位
                {job_description}
                
                请直接输出HTML格式的优化后的工作内容描述，不要包含Markdown代码块标记（如```html），不要有任何前言后语：
                1. 公司、职位和时间已在简历其他部分显示，请勿在描述中重复。
                2. **核心原则**：极端精简，干货满满。只写主要职责、业绩和技术栈。
                3. **风格要求**：使用简练的“动词+名词”结构。
                4. **格式强制**：必须使用无序列表 `<ul><li>` 格式，每点内容控制在一行内。
                5. 字数控制在100-200字之间。
                6. 不要使用任何缩进样式，保持左对齐。
                """
            else:
                # 没有岗位描述时，生成通用的工作描述优化
                prompt = f"""
                请你作为一位资深简历编辑，根据以下工作经历，直接提供润色和优化后的工作内容描述（HTML格式），不要有任何多余的寒暄、解释或代码块标记。
                
                ## 原始工作经历
                公司: {work['company']}
                职位: {work['role']}
                时间: {work['time_period']}
                描述: {work['description']}
                
                请直接输出HTML格式的优化后的工作内容描述，不要包含Markdown代码块标记（如```html），不要有任何前言后语：
                1. 公司、职位和时间已在简历其他部分显示，请勿在描述中重复。
                2. **核心原则**：极端精简，干货满满。只写主要职责、业绩和技术栈。
                3. **风格要求**：使用简练的“动词+名词”结构。
                4. **格式强制**：必须使用无序列表 `<ul><li>` 格式，每点内容控制在一行内。
                5. 字数控制在100-200字之间。
                6. 不要使用任何缩进样式，保持左对齐。
                """
            
            messages = [
                {"role": "system", "content": "你是一位资深简历编辑，擅长用简洁有力的语言描述工作经历。你的任务是直接、简洁地输出所需HTML内容，绝不包含任何前言、后语或Markdown代码块标记。"},
                {"role": "user", "content": prompt}
            ]
            
            response = self.call_ai_api(messages, temperature=0.7)
            
            content = response['choices'][0]['message']['content'].strip()
            # 清理可能的标记
            content = re.sub(r'^```html\s*', '', content)
            content = re.sub(r'\s*```$', '', content)
            
            # 确保描述内容有HTML标签，如果没有，添加<p>标签
            if not content.strip().startswith("<"):
                content = f"<p>{content}</p>"
            
            enhanced_works.append({
                'company': work['company'],
                'role': work['role'],
                'time_period': work['time_period'],
                'description': content
            })
            
        return enhanced_works
    
    def process_photo(self, photo_data):
        """处理照片数据（可以是文件路径或base64数据）"""
        try:
            # 检查是否已经是base64数据
            if isinstance(photo_data, str) and photo_data.startswith('data:image/'):
                # 已经是裁剪好的base64数据，直接返回
                return photo_data
                
            # 否则，假设这是一个文件路径
            if not os.path.exists(photo_data):
                return None
                
            # 打开图片并编码为base64
            with open(photo_data, 'rb') as img_file:
                img_data = base64.b64encode(img_file.read()).decode('utf-8')
                return f"data:image/jpeg;base64,{img_data}"
                
        except Exception as e:
            print(f"照片处理失败: {e}")
            return None
    
    def create_resume(self, job_description, output_basename=None, uploaded_photo=None):
        """生成HTML格式的简历"""
        
        # 1. 预处理：解析非结构化数据
        self.parse_raw_data()
        
        # 生成岗位相关内容
        print("正在生成与岗位匹配的简历内容...")
        job_specific_content = self.generate_job_specific_content(job_description)
        
        # 处理主修课程格式 - 确保是逗号分隔的单行文本
        if "主修课程" in job_specific_content:
            courses = job_specific_content["主修课程"]
            # 移除任何HTML标签
            courses = re.sub(r'<[^>]+>', '', courses)
            # 确保使用逗号分隔且没有多余换行
            courses = re.sub(r'\s+', ' ', courses).strip()
            courses = re.sub(r'，', ', ', courses)  # 统一使用英文逗号
            job_specific_content["主修课程"] = courses
        
        # 自我评价格式 - 移除缩进样式
        if "自我评价" in job_specific_content:
            evaluation = job_specific_content["自我评价"]
            # 移除已添加的缩进类
            evaluation = re.sub(r'class=["\']indent["\']', '', evaluation)
            job_specific_content["自我评价"] = evaluation
        
        # 增强项目经验
        print("正在优化项目经验...")
        enhanced_projects = self.enhance_project_experience(job_description)

        # 增强工作经验
        print("正在优化工作经验...")
        enhanced_works = self.enhance_work_experience(job_description)

        # 处理手动置顶技能（如果有）并将其置于AI生成技能之前
        def _format_manual_skills(manual_skills):
            """将 manual_skills 规范化为 HTML 字符串，保证每项使用 .skill-item 包裹"""
            if not manual_skills:
                return ''

            # 如果是单个字符串，可能已经是HTML或逗号分隔的纯文本
            if isinstance(manual_skills, str):
                s = manual_skills.strip()
                # 简单判断是不是HTML（包含<div>或<span>)
                if re.search(r'<\s*div|<\s*span|<\s*ul', s):
                    return s
                # 否则按逗号或换行分割
                parts = re.split(r'[,，\n]+', s)
            elif isinstance(manual_skills, list):
                parts = [str(x).strip() for x in manual_skills if str(x).strip()]
            else:
                # 其他类型，转为字符串并作为一项
                parts = [str(manual_skills).strip()]

            items = []
            for p in parts:
                if not p:
                    continue
                # 如果已经包含 .skill-item 类，则直接保留
                if re.search(r'class=["\']?skill-item["\']?', p):
                    items.append(p)
                else:
                    # 转义 HTML 特殊字符简单处理
                    esc = (p.replace('&', '&amp;')
                           .replace('<', '&lt;')
                           .replace('>', '&gt;'))
                    items.append(f"<div class='skill-item'>{esc}</div>")

            return ''.join(items)

        manual_skills = self.personal_info.get('manual_skills')
        manual_html = _format_manual_skills(manual_skills)

        # 合并AI生成的掌握技能，手工技能放在前
        ai_skills_html = job_specific_content.get('掌握技能', '') or ''
        # 如果AI返回的是纯文本（无<div>），则尝试按逗号分割并包装
        if ai_skills_html and not re.search(r'<\s*div|<\s*span|<\s*ul', ai_skills_html):
            parts = re.split(r'[,，\n]+', ai_skills_html)
            wrapped = ''.join([f"<div class='skill-item'>{p.strip()}</div>" for p in parts if p.strip()])
            ai_skills_html = wrapped

        # 最终的掌握技能HTML：手动在前，AI在后。如果两者都有逗号分隔或原生HTML则保留
        if manual_html and ai_skills_html:
            job_specific_content['掌握技能'] = manual_html + ai_skills_html
        elif manual_html:
            job_specific_content['掌握技能'] = manual_html
        else:
            job_specific_content['掌握技能'] = ai_skills_html
        
        # 修改项目经验中的缩进
        for project in enhanced_projects:
            # 移除项目描述中的缩进
            content = project['description']
            content = re.sub(r'text-indent:\s*2em;', '', content)
            content = re.sub(r'class=["\']indent["\']', '', content)
            project['description'] = content

        # 修改工作经验中的缩进
        for work in enhanced_works:
            content = work['description']
            content = re.sub(r'text-indent:\s*2em;', '', content)
            content = re.sub(r'class=["\']indent["\']', '', content)
            work['description'] = content
        
        # 设置输出文件名
        if not output_basename:
            date_str = datetime.now().strftime("%Y%m%d")
            job_type = job_description.split()[:2]
            if job_type:
                job_type = ''.join(job_type)
            else:
                job_type = "resume"
            output_basename = f"Resume_{date_str}_{job_type}"
        
        # 处理照片 - 可能是文件路径或已经裁剪好的base64数据
        photo_path = None
        if uploaded_photo:
            photo_path = self.process_photo(uploaded_photo)
        
        # 构建简历HTML内容
        print("正在构建简历HTML...")
        html_content = self.template.render(
            personal=self.personal_info,
            job_content=job_specific_content,
            projects=enhanced_projects,
            work_experiences=enhanced_works,
            photo_path=photo_path
        )
        
        # 保存HTML文件
        html_output_path = os.path.join(self.output_dir, f"{output_basename}.html")
        with open(html_output_path, 'w', encoding='utf-8') as html_file:
            html_file.write(html_content)
        
        print(f"简历已生成: {html_output_path}")
        return html_output_path

# 命令行功能如果需要单独使用
def main():
    parser = argparse.ArgumentParser(description="根据岗位描述生成定制简历")
    parser.add_argument("--job", "-j", help="岗位描述文件路径", required=True)
    parser.add_argument("--output", "-o", help="输出文件名基础名称(不含扩展名)", required=False)
    parser.add_argument("--photo", "-p", help="照片文件路径", required=False)
    args = parser.parse_args()
    
    # 读取岗位描述
    with open(args.job, 'r', encoding='utf-8') as f:
        job_description = f.read()
    
    # 生成简历
    resume_gen = ResumeGenerator()
    resume_gen.create_resume(job_description, args.output, uploaded_photo=args.photo)

if __name__ == "__main__":
    main()
