import requests
from flask import current_app
from app.services.cache_service import CacheService


def get_weather_by_location(lat, lon):
    """
    根据经纬度获取天气信息
    支持和风天气和OpenWeatherMap两种API

    Args:
        lat: 纬度
        lon: 经度

    Returns:
        dict: 天气信息，包含temperature, weather, humidity, wind等
    """
    provider = current_app.config.get('WEATHER_PROVIDER', 'qweather')
    ttl = current_app.config.get('CACHE_WEATHER_TTL', 21600)
    try:
        cache_key = f"{float(lat):.2f}:{float(lon):.2f}:{provider}"
    except (TypeError, ValueError):
        cache_key = f"{lat}:{lon}:{provider}"
    cached = CacheService.get_weather(cache_key)
    if cached is not None:
        return cached

    if provider == 'openweathermap':
        result = _get_weather_openweathermap(lat, lon)
    else:
        result = _get_weather_qweather(lat, lon)

    if isinstance(result, dict) and 'error' not in result:
        CacheService.set_weather(cache_key, result, ttl=ttl)
    return result


def _get_weather_qweather(lat, lon):
    """使用和风天气API获取天气"""
    api_key = current_app.config.get('WEATHER_API_KEY')
    if not api_key:
        return {"error": "天气API密钥未配置"}

    try:
        api_url = current_app.config.get('WEATHER_API_URL',
            'https://devapi.qweather.com/v7/weather/now')

        params = {
            'location': f'{lon},{lat}',
            'key': api_key
        }

        response = requests.get(api_url, params=params, timeout=10)

        try:
            data = response.json()
        except:
            return {"error": f"天气服务响应解析失败: HTTP {response.status_code}"}

        # 检查是否是新版错误格式 (Invalid Host等)
        if 'error' in data:
            error_info = data['error']
            error_type = error_info.get('type', '')
            if 'invalid-host' in error_type.lower():
                return {"error": "天气API Host未授权，请在和风天气控制台绑定域名，或切换到OpenWeatherMap (设置WEATHER_PROVIDER=openweathermap)"}
            return {"error": f"天气服务错误: {error_info.get('title', '未知错误')}"}

        api_code = data.get('code', '')
        if api_code != '200':
            error_messages = {
                '400': '请求参数错误',
                '401': 'API密钥认证失败',
                '402': '超过访问次数限制',
                '403': '无访问权限',
                '404': '查询的数据不存在',
                '500': '天气服务器内部错误'
            }
            error_msg = error_messages.get(api_code, f'未知错误({api_code})')
            return {"error": f"天气服务返回错误: {error_msg}"}

        now = data.get('now', {})

        return {
            "temperature": int(now.get('temp', 0)),
            "feels_like": int(now.get('feelsLike', 0)),
            "weather": now.get('text', '未知'),
            "humidity": int(now.get('humidity', 0)),
            "wind_dir": now.get('windDir', ''),
            "wind_scale": now.get('windScale', ''),
            "icon": now.get('icon', ''),
            "update_time": data.get('updateTime', ''),
            "provider": "qweather"
        }

    except requests.exceptions.Timeout:
        return {"error": "天气服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"天气服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取天气失败: {str(e)}"}


def _get_weather_openweathermap(lat, lon):
    """使用OpenWeatherMap API获取天气"""
    api_key = current_app.config.get('WEATHER_API_KEY')
    if not api_key:
        return {"error": "天气API密钥未配置"}

    try:
        api_url = "https://api.openweathermap.org/data/2.5/weather"

        params = {
            'lat': lat,
            'lon': lon,
            'appid': api_key,
            'units': 'metric',
            'lang': 'zh_cn'
        }

        response = requests.get(api_url, params=params, timeout=10)

        if response.status_code == 401:
            return {"error": "OpenWeatherMap API密钥无效"}
        if response.status_code != 200:
            return {"error": f"天气服务请求失败: HTTP {response.status_code}"}

        data = response.json()

        main = data.get('main', {})
        weather = data.get('weather', [{}])[0]
        wind = data.get('wind', {})

        # 风向转换
        wind_deg = wind.get('deg', 0)
        wind_dirs = ['北', '东北', '东', '东南', '南', '西南', '西', '西北']
        wind_dir = wind_dirs[int((wind_deg + 22.5) / 45) % 8]

        # 风速转风力等级 (m/s to 级)
        wind_speed = wind.get('speed', 0)
        if wind_speed < 0.3:
            wind_scale = '0'
        elif wind_speed < 1.6:
            wind_scale = '1'
        elif wind_speed < 3.4:
            wind_scale = '2'
        elif wind_speed < 5.5:
            wind_scale = '3'
        elif wind_speed < 8.0:
            wind_scale = '4'
        elif wind_speed < 10.8:
            wind_scale = '5'
        elif wind_speed < 13.9:
            wind_scale = '6'
        elif wind_speed < 17.2:
            wind_scale = '7'
        else:
            wind_scale = '8+'

        return {
            "temperature": int(main.get('temp', 0)),
            "feels_like": int(main.get('feels_like', 0)),
            "weather": weather.get('description', '未知'),
            "humidity": int(main.get('humidity', 0)),
            "wind_dir": wind_dir,
            "wind_scale": wind_scale,
            "icon": weather.get('icon', ''),
            "update_time": "",
            "provider": "openweathermap"
        }

    except requests.exceptions.Timeout:
        return {"error": "天气服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"天气服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取天气失败: {str(e)}"}


def get_weather_by_city(city_name):
    """
    根据城市名获取天气信息

    Args:
        city_name: 城市名称

    Returns:
        dict: 天气信息
    """
    provider = current_app.config.get('WEATHER_PROVIDER', 'qweather')
    ttl = current_app.config.get('CACHE_WEATHER_TTL', 21600)
    normalized_city = (city_name or '').strip().lower()
    cache_key = f"city:{normalized_city}:{provider}"
    cached = CacheService.get_weather(cache_key)
    if cached is not None:
        return cached

    if provider == 'openweathermap':
        result = _get_weather_by_city_openweathermap(city_name)
    else:
        result = _get_weather_by_city_qweather(city_name)

    if isinstance(result, dict) and 'error' not in result:
        CacheService.set_weather(cache_key, result, ttl=ttl)
    return result


def _get_weather_by_city_qweather(city_name):
    """使用和风天气API根据城市获取天气"""
    api_key = current_app.config.get('WEATHER_API_KEY')
    if not api_key:
        return {"error": "天气API密钥未配置"}

    try:
        geo_url = current_app.config.get('WEATHER_GEO_URL',
            'https://geoapi.qweather.com/v2/city/lookup')

        geo_params = {
            'location': city_name,
            'key': api_key
        }

        geo_response = requests.get(geo_url, params=geo_params, timeout=10)
        geo_data = geo_response.json()

        # 检查错误
        if 'error' in geo_data:
            error_info = geo_data['error']
            if 'invalid-host' in error_info.get('type', '').lower():
                return {"error": "天气API Host未授权，请在和风天气控制台绑定域名"}
            return {"error": f"天气服务错误: {error_info.get('title', '未知错误')}"}

        if geo_data.get('code') != '200' or not geo_data.get('location'):
            return {"error": "未找到该城市"}

        location_id = geo_data['location'][0]['id']
        city_info = {
            "name": geo_data['location'][0]['name'],
            "adm1": geo_data['location'][0].get('adm1', ''),
            "adm2": geo_data['location'][0].get('adm2', '')
        }

        api_url = current_app.config.get('WEATHER_API_URL',
            'https://devapi.qweather.com/v7/weather/now')

        params = {
            'location': location_id,
            'key': api_key
        }

        response = requests.get(api_url, params=params, timeout=10)
        data = response.json()

        if 'error' in data:
            return {"error": f"天气服务错误: {data['error'].get('title', '未知错误')}"}

        if data.get('code') != '200':
            return {"error": f"天气服务返回错误: {data.get('code')}"}

        now = data.get('now', {})

        return {
            "city": city_info,
            "temperature": int(now.get('temp', 0)),
            "feels_like": int(now.get('feelsLike', 0)),
            "weather": now.get('text', '未知'),
            "humidity": int(now.get('humidity', 0)),
            "wind_dir": now.get('windDir', ''),
            "wind_scale": now.get('windScale', ''),
            "icon": now.get('icon', ''),
            "update_time": data.get('updateTime', ''),
            "provider": "qweather"
        }

    except requests.exceptions.Timeout:
        return {"error": "天气服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"天气服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取天气失败: {str(e)}"}


def _get_weather_by_city_openweathermap(city_name):
    """使用OpenWeatherMap API根据城市获取天气"""
    api_key = current_app.config.get('WEATHER_API_KEY')
    if not api_key:
        return {"error": "天气API密钥未配置"}

    try:
        api_url = "https://api.openweathermap.org/data/2.5/weather"

        params = {
            'q': city_name,
            'appid': api_key,
            'units': 'metric',
            'lang': 'zh_cn'
        }

        response = requests.get(api_url, params=params, timeout=10)

        if response.status_code == 401:
            return {"error": "OpenWeatherMap API密钥无效"}
        if response.status_code == 404:
            return {"error": "未找到该城市"}
        if response.status_code != 200:
            return {"error": f"天气服务请求失败: HTTP {response.status_code}"}

        data = response.json()

        main = data.get('main', {})
        weather = data.get('weather', [{}])[0]
        wind = data.get('wind', {})

        wind_deg = wind.get('deg', 0)
        wind_dirs = ['北', '东北', '东', '东南', '南', '西南', '西', '西北']
        wind_dir = wind_dirs[int((wind_deg + 22.5) / 45) % 8]

        wind_speed = wind.get('speed', 0)
        if wind_speed < 0.3:
            wind_scale = '0'
        elif wind_speed < 1.6:
            wind_scale = '1'
        elif wind_speed < 3.4:
            wind_scale = '2'
        elif wind_speed < 5.5:
            wind_scale = '3'
        elif wind_speed < 8.0:
            wind_scale = '4'
        elif wind_speed < 10.8:
            wind_scale = '5'
        elif wind_speed < 13.9:
            wind_scale = '6'
        elif wind_speed < 17.2:
            wind_scale = '7'
        else:
            wind_scale = '8+'

        return {
            "city": {
                "name": data.get('name', city_name),
                "adm1": data.get('sys', {}).get('country', ''),
                "adm2": ""
            },
            "temperature": int(main.get('temp', 0)),
            "feels_like": int(main.get('feels_like', 0)),
            "weather": weather.get('description', '未知'),
            "humidity": int(main.get('humidity', 0)),
            "wind_dir": wind_dir,
            "wind_scale": wind_scale,
            "icon": weather.get('icon', ''),
            "update_time": "",
            "provider": "openweathermap"
        }

    except requests.exceptions.Timeout:
        return {"error": "天气服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"天气服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取天气失败: {str(e)}"}


def get_clothing_suggestion_by_weather(weather_info):
    """
    根据天气信息生成穿衣建议关键词

    Args:
        weather_info: 天气信息字典

    Returns:
        dict: 穿衣建议，包含适合的分类、季节等
    """
    temp = weather_info.get('temperature', 20)
    weather_text = weather_info.get('weather', '')

    suggestion = {
        "season": [],
        "categories": [],
        "tips": ""
    }

    if temp >= 28:
        suggestion["season"] = ["夏"]
        suggestion["categories"] = ["T恤", "短裤", "连衣裙", "凉鞋", "短袖"]
        suggestion["tips"] = "天气炎热，建议穿着轻薄透气的衣物"
    elif temp >= 22:
        suggestion["season"] = ["夏", "四季"]
        suggestion["categories"] = ["T恤", "衬衫", "休闲裤", "休闲鞋"]
        suggestion["tips"] = "气温舒适，可以穿着轻便的春夏装"
    elif temp >= 15:
        suggestion["season"] = ["春", "秋", "四季"]
        suggestion["categories"] = ["衬衫", "卫衣", "针织衫", "休闲裤", "休闲鞋"]
        suggestion["tips"] = "气温适中，建议穿着薄外套或长袖"
    elif temp >= 8:
        suggestion["season"] = ["春", "秋"]
        suggestion["categories"] = ["卫衣", "夹克", "风衣", "毛衣", "休闲裤", "运动鞋"]
        suggestion["tips"] = "天气微凉，建议穿着外套，注意保暖"
    elif temp >= 0:
        suggestion["season"] = ["冬", "秋"]
        suggestion["categories"] = ["大衣", "羽绒服", "毛衣", "棉服", "靴子", "围巾", "手套"]
        suggestion["tips"] = "天气寒冷，建议穿着保暖外套"
    else:
        suggestion["season"] = ["冬"]
        suggestion["categories"] = ["羽绒服", "棉服", "大衣", "毛衣", "靴子", "围巾", "手套", "帽子"]
        suggestion["tips"] = "天气严寒，请注意防寒保暖"

    if "雨" in weather_text or "rain" in weather_text.lower():
        suggestion["tips"] += "，今天有雨，建议携带雨具"
        if "运动鞋" in suggestion["categories"]:
            suggestion["categories"].remove("运动鞋")
        if "靴子" not in suggestion["categories"]:
            suggestion["categories"].append("靴子")

    if "雪" in weather_text or "snow" in weather_text.lower():
        suggestion["tips"] += "，今天有雪，注意防滑保暖"
        if "靴子" not in suggestion["categories"]:
            suggestion["categories"].append("靴子")

    wind_scale = weather_info.get('wind_scale', '0')
    try:
        if int(wind_scale.replace('+', '')) >= 5:
            suggestion["tips"] += "，风力较大，注意防风"
    except:
        pass

    return suggestion
