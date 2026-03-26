from flask import Blueprint, request, jsonify, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.models.garment import Garment
from app.utils import (
    get_weather_by_location,
    get_weather_by_city,
    get_clothing_suggestion_by_weather,
    get_outfit_recommendation,
    get_quick_recommendation,
    get_image_outfit_recommendation
)

recommend_bp = Blueprint('recommend', __name__)


@recommend_bp.route('/weather', methods=['GET'])
@jwt_required()
def get_weather():
    """获取天气信息"""
    lat = request.args.get('lat', type=float)
    lon = request.args.get('lon', type=float)
    city = request.args.get('city')

    if lat is not None and lon is not None:
        weather = get_weather_by_location(lat, lon)
    elif city:
        weather = get_weather_by_city(city)
    else:
        return jsonify({'error': '请提供位置信息（经纬度或城市名）'}), 400

    if 'error' in weather:
        return jsonify(weather), 400

    # 添加穿衣建议
    suggestion = get_clothing_suggestion_by_weather(weather)
    weather['clothing_suggestion'] = suggestion

    return jsonify(weather), 200


@recommend_bp.route('/weather/status', methods=['GET'])
@jwt_required()
def get_weather_status():
    """获取天气功能状态"""
    api_key = current_app.config.get('WEATHER_API_KEY', '')
    return jsonify({
        'weather_enabled': bool(api_key),
        'provider': '和风天气' if api_key else ''
    }), 200


@recommend_bp.route('/outfit', methods=['POST'])
@jwt_required()
def get_outfit():
    """获取AI穿搭推荐"""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    # 获取天气信息
    weather_info = data.get('weather')
    if not weather_info:
        lat = data.get('lat')
        lon = data.get('lon')
        city = data.get('city')

        if lat is not None and lon is not None:
            weather_info = get_weather_by_location(lat, lon)
        elif city:
            weather_info = get_weather_by_city(city)
        else:
            # 使用默认天气
            weather_info = {
                'temperature': 20,
                'feels_like': 20,
                'weather': '晴',
                'humidity': 50
            }

    if 'error' in weather_info:
        return jsonify(weather_info), 400

    # 获取用户衣橱
    garments = Garment.query.filter_by(user_id=user_id).all()

    if not garments:
        return jsonify({'error': '衣橱为空，请先添加一些服饰'}), 400

    # 检查是否使用AI推荐
    use_ai = data.get('use_ai', True) and current_app.config.get('AI_ENABLED')

    if use_ai:
        recommendation = get_outfit_recommendation(weather_info, garments)
    else:
        recommendation = get_quick_recommendation(weather_info, garments)

    if 'error' in recommendation:
        # 如果AI失败，降级到快速推荐
        recommendation = get_quick_recommendation(weather_info, garments)
        recommendation['fallback'] = True

    recommendation['weather'] = weather_info

    return jsonify(recommendation), 200


@recommend_bp.route('/outfit/quick', methods=['POST'])
@jwt_required()
def get_quick_outfit():
    """获取快速穿搭推荐（基于规则，不调用AI）"""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    # 获取天气信息
    weather_info = data.get('weather')
    if not weather_info:
        lat = data.get('lat')
        lon = data.get('lon')
        city = data.get('city')

        if lat is not None and lon is not None:
            weather_info = get_weather_by_location(lat, lon)
        elif city:
            weather_info = get_weather_by_city(city)
        else:
            weather_info = {
                'temperature': 20,
                'feels_like': 20,
                'weather': '晴',
                'humidity': 50
            }

    if 'error' in weather_info:
        return jsonify(weather_info), 400

    # 获取用户衣橱
    garments = Garment.query.filter_by(user_id=user_id).all()

    if not garments:
        return jsonify({'error': '衣橱为空，请先添加一些服饰'}), 400

    recommendation = get_quick_recommendation(weather_info, garments)
    recommendation['weather'] = weather_info

    return jsonify(recommendation), 200


@recommend_bp.route('/outfit/image', methods=['POST'])
@jwt_required()
def get_image_outfit():
    """获取基于图片的AI穿搭推荐（发送实际图片给AI分析颜色、款式）"""
    user_id = int(get_jwt_identity())
    data = request.get_json() or {}

    # 获取天气信息
    weather_info = data.get('weather')
    if not weather_info:
        lat = data.get('lat')
        lon = data.get('lon')
        city = data.get('city')

        if lat is not None and lon is not None:
            weather_info = get_weather_by_location(lat, lon)
        elif city:
            weather_info = get_weather_by_city(city)
        else:
            weather_info = {
                'temperature': 20,
                'feels_like': 20,
                'weather': '晴',
                'humidity': 50
            }

    if 'error' in weather_info:
        return jsonify(weather_info), 400

    # 获取用户衣橱
    garments = Garment.query.filter_by(user_id=user_id).all()

    if not garments:
        return jsonify({'error': '衣橱为空，请先添加一些服饰'}), 400

    # 获取上传文件夹路径
    upload_folder = current_app.config.get('UPLOAD_FOLDER')

    # 调用图片推荐
    recommendation = get_image_outfit_recommendation(weather_info, garments, upload_folder)

    if 'error' in recommendation:
        # 如果图片推荐失败，降级到文字推荐
        recommendation = get_outfit_recommendation(weather_info, garments)
        if 'error' in recommendation:
            recommendation = get_quick_recommendation(weather_info, garments)
        recommendation['fallback'] = True

    recommendation['weather'] = weather_info

    return jsonify(recommendation), 200
