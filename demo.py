"""演示用的示例代码，包含若干故意埋入的常见问题，供测试审查效果。"""
import os


def divide(a, b):
    # 问题1：除零未校验
    return a / b


def read_config(path):
    # 问题2：未处理文件不存在的异常
    with open(path) as f:
        return f.read()


def get_user_name(user_id):
    # 问题3：SQL 注入风险（字符串拼接）
    query = "SELECT name FROM users WHERE id = " + str(user_id)
    return query


def process_data(items):
    # 问题4：变量名误导 + 未用到的导入
    result = []
    for i in range(len(items)):
        result.append(items[i] * 2)
    # 问题5：潜在越界
    first = items[0]
    return result, first


def read_secret():
    # 问题6：敏感信息硬编码
    api_key = "sk-this-is-a-hardcoded-secret"
    return api_key
