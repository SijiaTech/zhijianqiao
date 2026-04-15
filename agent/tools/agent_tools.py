import os
from utils.logger_handler import logger
from langchain_core.tools import tool
from rag.rag_service import RagSummarizeService
import random
from utils.config_handler import agent_conf
from utils.path_tool import get_abs_path
import json
from urllib.parse import urlencode
from urllib.request import urlopen
from urllib.error import URLError, HTTPError
import re

rag = RagSummarizeService()

# 模拟10位听障用户数据
user_ids = ["1001", "1002", "1003", "1004", "1005", "1006", "1007", "1008", "1009", "1010"]

# 用户画像标签（用于报告个性化）
user_profiles = {
    "1001": "28岁|先天听障|职场办公",
    "1002": "35岁|后天听损|线下零售",
    "1003": "42岁|中度听障|家庭主妇",
    "1004": "22岁|轻度听损|大学生",
    "1005": "55岁|重度听障|退休老人",
    "1006": "30岁|听障|外卖骑手",
    "1007": "26岁|先天听障|自由职业",
    "1008": "48岁|后天听损|企业管理",
    "1009": "20岁|轻度听损|艺术生",
    "1010": "38岁|中度听障|特教老师",
}

month_arr = ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06",
             "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"]
external_data = {}

_IPV4_RE = re.compile(
    r"^(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\."
    r"(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\."
    r"(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\."
    r"(25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)$"
)


def _is_valid_ipv4(ip: str) -> bool:
    return bool(_IPV4_RE.match(ip or ""))


def _get_public_ip() -> str:
    ip_sources = agent_conf.get("public_ip_sources", [
        "https://ipv4.icanhazip.com",
    ])
    timeout = float(agent_conf.get("public_ip_timeout", 3))
    for source in ip_sources:
        try:
            with urlopen(source, timeout=timeout) as resp:
                ip = resp.read().decode("utf-8").strip()
                if _is_valid_ipv4(ip):
                    return ip
        except Exception:
            continue
    return ""


GAODE_BASE_URL = agent_conf.get("gaode_base_url")
GAODE_TIMEOUT = float(agent_conf.get("gaode_timeout"))


def _gaode_get(path: str, params: dict) -> dict:
    gaode_key = (agent_conf.get("gaodekey") or "").strip()
    if not gaode_key:
        raise ValueError("agent.yml中未配置gaodekey")

    query = dict(params)
    query["key"] = gaode_key
    url = f"{GAODE_BASE_URL}{path}?{urlencode(query)}"

    try:
        with urlopen(url, timeout=GAODE_TIMEOUT) as resp:
            data = resp.read().decode("utf-8")
            return json.loads(data)
    except HTTPError as e:
        raise RuntimeError(f"高德HTTP错误: {e.code}") from e
    except URLError as e:
        raise RuntimeError(f"高德网络错误: {e.reason}") from e
    except Exception as e:
        raise RuntimeError(f"高德请求异常: {str(e)}") from e


def _resolve_city_to_adcode(city: str) -> tuple[str, str]:
    geo = _gaode_get("/v3/geocode/geo", {"address": city})
    if geo.get("status") != "1" or not geo.get("geocodes"):
        raise RuntimeError(f"城市解析失败: {geo.get('info', 'unknown')}")

    first = geo["geocodes"][0]
    adcode = first.get("adcode")
    if not adcode:
        raise RuntimeError("城市解析成功但未返回adcode")

    resolved_city = first.get("city") or first.get("district") or city
    if isinstance(resolved_city, list):
        resolved_city = "".join(resolved_city)

    return str(resolved_city), str(adcode)


@tool(description="获取指定城市的天气信息，用于判断翻译设备的环境适应性（如暴雨/高温/严寒可能影响户外翻译）")
def get_weather(city: str) -> str:
    if not city or not city.strip():
        return "未提供城市名称，无法查询天气"

    try:
        resolved_city, adcode = _resolve_city_to_adcode(city.strip())
        weather = _gaode_get(
            "/v3/weather/weatherInfo",
            {"city": adcode, "extensions": "base"},
        )

        if weather.get("status") != "1" or not weather.get("lives"):
            return f"城市{resolved_city}天气查询失败"

        live = weather["lives"][0]
        condition = live.get("weather", "未知")
        temperature = live.get("temperature", "未知")
        wind_power = live.get("windpower", "未知")

        # 针对翻译设备给出环境提示
        tips = ""
        try:
            temp = int(temperature)
            if temp < -5:
                tips = "⚠️ 严寒环境，建议室内使用或做好设备防护，低温可能缩短续航"
            elif temp > 38:
                tips = "⚠️ 高温环境，注意设备散热，避免长时间直晒"
        except ValueError:
            pass

        if "暴雨" in condition or "大雪" in condition:
            tips = "⚠️ 极端天气，户外翻译准确率可能下降，建议室内使用"

        result = f"{resolved_city}：{condition}，{temperature}°C，风力{wind_power}级"
        if tips:
            result += f"\n{tips}"
        return result

    except Exception as e:
        logger.error(f"[get_weather]查询失败 city={city} err={str(e)}")
        return f"{city}天气查询失败，请稍后重试"


@tool(description="获取用户所在城市，用于配合天气查询判断翻译设备环境适配性")
def get_user_location() -> str:
    try:
        public_ip = _get_public_ip()
        params = {"ip": public_ip} if public_ip else {}
        ip_info = _gaode_get("/v3/ip", params)

        if ip_info.get("status") != "1":
            logger.warning(f"[get_user_location]定位失败 info={ip_info.get('info')}")
            return "未知城市"

        city = ip_info.get("city", "")
        province = ip_info.get("province", "")

        if isinstance(city, list):
            city = "".join(city)
        if isinstance(province, list):
            province = "".join(province)

        city = str(city).strip()
        province = str(province).strip()

        return city if city else (province if province else "未知城市")

    except Exception as e:
        logger.error(f"[get_user_location]定位失败 err={str(e)}")
        return "未知城市"


@tool(description="从知识库检索指间桥翻译系统相关资料（技术参数、使用场景、助残政策等）")
def rag_summarize(query: str) -> str:
    return rag.rag_summarize(query)


@tool(description="获取当前用户ID（模拟听障用户），以纯字符串形式返回")
def get_user_id() -> str:
    uid = random.choice(user_ids)
    profile = user_profiles.get(uid, "")
    return f"{uid}（{profile}）"


@tool(description="获取当前月份，以YYYY-MM格式返回")
def get_current_month() -> str:
    from datetime import datetime
    return datetime.now().strftime("%Y-%m")


def generate_external_data():
    if not external_data:
        external_data_path = get_abs_path(agent_conf["external_data_path"])

        if not os.path.exists(external_data_path):
            raise FileNotFoundError(f"外部数据文件{external_data_path}不存在")

        with open(external_data_path, "r", encoding="utf-8") as f:
            for line in f.readlines()[1:]:
                arr: list[str] = line.strip().split(",")

                if len(arr) < 6:
                    continue

                user_id: str = arr[0].replace('"', "")
                feature: str = arr[1].replace('"', "")
                efficiency: str = arr[2].replace('"', "")
                device_status: str = arr[3].replace('"', "")
                comparison: str = arr[4].replace('"', "")
                time: str = arr[5].replace('"', "")

                if user_id not in external_data:
                    external_data[user_id] = {}

                external_data[user_id][time] = {
                    "特征": feature,
                    "翻译效率": efficiency,
                    "设备状态": device_status,
                    "对比": comparison,
                }


@tool(description="获取指定用户指定月份的翻译使用记录，入参：user_id（数字字符串如1001）、month（YYYY-MM格式）")
def fetch_external_data(user_id: str, month: str) -> str:
    generate_external_data()

    try:
        # user_id可能带profile信息如"1001（28岁|先天听障|职场办公）"，提取数字
        import re
        uid = re.match(r"(\d+)", user_id)
        uid = uid.group(1) if uid else user_id

        data = external_data[uid][month]
        return json.dumps(data, ensure_ascii=False)
    except KeyError:
        logger.warning(f"[fetch_external_data]未检索到用户{user_id}在{month}的记录")
        return ""


@tool(description="触发报告模式，调用后系统自动切换为翻译使用报告生成提示词。无入参无返回值。仅在用户要求生成翻译报告时调用。")
def fill_context_for_report():
    return "fill_context_for_report已调用"
