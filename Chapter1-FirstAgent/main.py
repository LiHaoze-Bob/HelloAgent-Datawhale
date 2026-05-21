import re
import os
from LLM import OpenAICompatibleClient
from tool import available_tools

# --- 1. 配置LLM客户端 ---
# 请根据您使用的服务，将这里替换成对应的凭证和地址
# 示例配置（请替换为您的实际配置）：
API_KEY = "sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 替换为您的API密钥
BASE_URL = "https://api.openai.com/v1"  # 替换为您的API地址（如使用OpenAI则保持不变）
MODEL_ID = "gpt-3.5-turbo"  # 替换为您要使用的模型ID
TAVILY_API_KEY = "tvly-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx"  # 替换为您的Tavily API密钥

# 设置Tavily API密钥到环境变量
os.environ['TAVILY_API_KEY'] = TAVILY_API_KEY

# 初始化LLM客户端
llm = OpenAICompatibleClient(
    model=MODEL_ID,
    api_key=API_KEY,
    base_url=BASE_URL
)

# --- 1.1 系统提示词 ---
# 定义Agent的行为准则和能力范围
AGENT_SYSTEM_PROMPT = """
你是一个智能旅行助手，可以帮助用户查询天气和推荐旅游景点。
你可以使用以下工具：
1. get_weather(city): 查询指定城市的天气情况
2. get_attraction(city, weather): 根据城市和天气推荐合适的旅游景点

使用指南：
1. 首先分析用户需求，确定需要哪些信息
2. 按需调用工具获取信息
3. 整合所有信息，给出完整的回答
4. 当任务完成时，使用 finish(answer="最终回答") 结束对话

输出格式要求：
Thought: 分析当前情况和下一步行动
Action: 调用工具（格式：工具名(参数名="参数值")）
"""

# --- 2. 初始化 ---
user_prompt = "你好，请帮我查询一下今天北京的天气，然后根据天气推荐一个合适的旅游景点。"
prompt_history = [f"用户请求: {user_prompt}"]

print(f"用户输入: {user_prompt}\n" + "="*40)

# --- 3. 运行主循环 ---
for i in range(5): # 设置最大循环次数
    print(f"--- 循环 {i+1} ---\n")
    
    # 3.1. 构建Prompt
    full_prompt = "\n".join(prompt_history)
    
    # 3.2. 调用LLM进行思考
    llm_output = llm.generate(full_prompt, system_prompt=AGENT_SYSTEM_PROMPT)
    # 模型可能会输出多余的Thought-Action，需要截断
    match = re.search(r'(Thought:.*?Action:.*?)(?=\n\s*(?:Thought:|Action:|Observation:)|\Z)', llm_output, re.DOTALL)
    if match:
        truncated = match.group(1).strip()
        if truncated != llm_output.strip():
            llm_output = truncated
            print("已截断多余的 Thought-Action 对")
    print(f"模型输出:\n{llm_output}\n")
    prompt_history.append(llm_output)
    
    # 3.3. 解析并执行行动
    action_match = re.search(r"Action: (.*)", llm_output, re.DOTALL)
    if not action_match:
        print("解析错误:模型输出中未找到 Action。")
        break
    action_str = action_match.group(1).strip()

    if action_str.startswith("finish"):
        final_answer = re.search(r'finish\(answer="(.*)"\)', action_str).group(1)
        print(f"任务完成，最终答案: {final_answer}")
        break
    
    tool_name = re.search(r"(\w+)\(", action_str).group(1)
    args_str = re.search(r"\((.*)\)", action_str).group(1)
    kwargs = dict(re.findall(r'(\w+)="([^"]*)"', args_str))

    if tool_name in available_tools:
        observation = available_tools[tool_name](**kwargs)
    else:
        observation = f"错误:未定义的工具 '{tool_name}'"

    # 3.4. 记录观察结果
    observation_str = f"Observation: {observation}"
    print(f"{observation_str}\n" + "="*40)
    prompt_history.append(observation_str)
