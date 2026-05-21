# 导入所有工具函数
from weather_search import get_weather
from search_attraction import get_attraction

# 将所有工具函数放入一个字典，方便后续调用
available_tools = {
    "get_weather": get_weather,
    "get_attraction": get_attraction,
}