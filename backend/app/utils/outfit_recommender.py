import json
import base64
import os
import requests
from flask import current_app
from app.utils.ai_analyzer import encode_image_to_base64, get_image_mime_type, GARMENT_CATEGORIES

def get_outfit_recommendation_prompt(weather_info: object, wardrobe_summary: object) -> object:
    """生成AI穿搭推荐的prompt"""
    temp = weather_info.get('temperature', 20)
    feels_like = weather_info.get('feels_like', temp)
    weather_text = weather_info.get('weather', '晴')
    humidity = weather_info.get('humidity', 50)
    wind = weather_info.get('wind_dir', '') + weather_info.get('wind_scale', '') + '级'

    return f"""你是一位专业的时尚穿搭顾问。请根据以下信息为用户推荐今日穿搭方案。

## 当前天气信息
- 温度: {temp}°C (体感温度: {feels_like}°C)
- 天气: {weather_text}
- 湿度: {humidity}%
- 风力: {wind}

## 用户衣橱概况
{wardrobe_summary}

## 要求
1. 根据天气情况推荐合适的穿搭组合
2. 从用户现有衣橱中选择服饰进行搭配
3. 考虑服饰的颜色搭配和风格协调
4. 提供2-3套不同风格的搭配方案

请严格按照以下JSON格式返回推荐结果：

{{
    "weather_summary": "简短的天气总结和穿衣建议",
    "recommendations": [
        {{
            "style": "搭配风格名称，如：休闲舒适、商务正式、运动活力等",
            "items": [
                {{
                    "garment_id": 服饰ID（从衣橱中选择）,
                    "garment_name": "服饰名称",
                    "category": "分类",
                    "role": "在搭配中的角色，如：上装、下装、外套、鞋子、配饰等"
                }}
            ],
            "tips": "这套搭配的穿着建议",
            "occasion": "适合的场合"
        }}
    ],
    "general_tips": "今日穿搭的总体建议"
}}

注意：
1. 推荐的garment_id必须是衣橱中存在的服饰
2. 每套搭配应该是完整的，包含上装、下装（或连衣裙）、鞋子
3. 可以根据天气添加配饰推荐（帽子、围巾等）
4. 如果衣橱中没有合适的服饰，可以在tips中说明缺少什么
5. 只返回JSON，不要有任何解释文字"""


def build_wardrobe_summary(garments):
    """
    构建衣橱概况描述

    Args:
        garments: 服饰列表

    Returns:
        str: 衣橱描述文本
    """
    if not garments:
        return "用户衣橱为空"

    # 按分类统计
    by_category = {}
    for g in garments:
        cat = g.get('category', '其他') or '其他'
        if cat not in by_category:
            by_category[cat] = []
        by_category[cat].append(g)

    # 构建描述
    lines = [f"共有 {len(garments)} 件服饰:\n"]

    for category, items in by_category.items():
        lines.append(f"\n【{category}】({len(items)}件)")
        for item in items[:10]:  # 每个分类最多显示10件
            desc_parts = [f"ID:{item['id']}"]
            if item.get('name'):
                desc_parts.append(item['name'])
            if item.get('brand'):
                desc_parts.append(f"品牌:{item['brand']}")
            if item.get('season'):
                desc_parts.append(f"季节:{item['season']}")
            lines.append(f"  - {', '.join(desc_parts)}")
        if len(items) > 10:
            lines.append(f"  ... 还有 {len(items) - 10} 件")

    return '\n'.join(lines)


def get_outfit_recommendation(weather_info, garments):
    """
    获取AI穿搭推荐

    Args:
        weather_info: 天气信息字典
        garments: 用户衣橱服饰列表

    Returns:
        dict: 推荐结果
    """
    if not current_app.config.get('AI_ENABLED'):
        return {"error": "AI功能未启用"}

    api_key = current_app.config.get('AI_API_KEY')
    if not api_key:
        return {"error": "AI API密钥未配置"}

    if not garments:
        return {"error": "衣橱为空，请先添加一些服饰"}

    api_url = current_app.config.get('AI_API_URL')
    model = current_app.config.get('AI_MODEL', 'qwen-plus')  # 文本推荐可以用更快的模型

    # 构建衣橱摘要
    wardrobe_summary = build_wardrobe_summary([g.to_dict() if hasattr(g, 'to_dict') else g for g in garments])

    # 构建prompt
    prompt = get_outfit_recommendation_prompt(weather_info, wardrobe_summary)

    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model.replace('-vl', ''),  # 使用文本模型
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 2000,
            "temperature": 0.7
        }

        response = requests.post(
            api_url,
            headers=headers,
            json=payload,
            timeout=60
        )

        if response.status_code != 200:
            return {"error": f"AI服务请求失败: {response.status_code}"}

        result = response.json()

        if 'choices' not in result or len(result['choices']) == 0:
            return {"error": "AI返回结果为空"}

        content = result['choices'][0]['message']['content']

        # 解析JSON
        content = content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.startswith('```'):
            content = content[3:]
        if content.endswith('```'):
            content = content[:-3]
        content = content.strip()

        recommendation = json.loads(content)

        # 验证推荐的服饰ID是否存在
        valid_ids = {g['id'] if isinstance(g, dict) else g.id for g in garments}
        for rec in recommendation.get('recommendations', []):
            rec['items'] = [
                item for item in rec.get('items', [])
                if item.get('garment_id') in valid_ids
            ]

        return recommendation

    except json.JSONDecodeError as e:
        return {"error": f"AI返回格式解析失败: {str(e)}"}
    except requests.exceptions.Timeout:
        return {"error": "AI服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"AI服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取推荐失败: {str(e)}"}


def get_quick_recommendation(weather_info, garments):
    """
    快速穿搭推荐（基于规则，不调用AI）

    Args:
        weather_info: 天气信息
        garments: 服饰列表

    Returns:
        dict: 推荐结果
    """
    from app.utils.weather import get_clothing_suggestion_by_weather

    suggestion = get_clothing_suggestion_by_weather(weather_info)
    suggested_seasons = suggestion['season']
    suggested_categories = suggestion['categories']

    # 从衣橱中筛选匹配的服饰
    garment_list = [g.to_dict() if hasattr(g, 'to_dict') else g for g in garments]

    matched = []
    for g in garment_list:
        # 检查季节匹配
        season_match = not g.get('season') or g.get('season') in suggested_seasons or g.get('season') == '四季'
        # 检查分类匹配
        category_match = g.get('category') in suggested_categories

        if season_match and category_match:
            matched.append({
                'garment': g,
                'match_score': 2 if category_match else 1
            })
        elif season_match:
            matched.append({
                'garment': g,
                'match_score': 1
            })

    # 按匹配度排序
    matched.sort(key=lambda x: x['match_score'], reverse=True)

    # 分组
    tops = [m['garment'] for m in matched if m['garment'].get('category') in
            ['T恤', '衬衫', 'Polo衫', '卫衣', '毛衣', '针织衫', '背心', '吊带']]
    outerwear = [m['garment'] for m in matched if m['garment'].get('category') in
                 ['西装', '夹克', '牛仔外套', '风衣', '大衣', '羽绒服', '棉服', '皮衣', '开衫', '马甲', '冲锋衣']]
    bottoms = [m['garment'] for m in matched if m['garment'].get('category') in
               ['牛仔裤', '休闲裤', '西裤', '运动裤', '短裤', '半身裙', '打底裤']]
    dresses = [m['garment'] for m in matched if m['garment'].get('category') in
               ['连衣裙']]
    shoes = [m['garment'] for m in matched if m['garment'].get('category') in
             ['运动鞋', '休闲鞋', '皮鞋', '帆布鞋', '凉鞋', '拖鞋', '靴子', '高跟鞋']]
    accessories = [m['garment'] for m in matched if m['garment'].get('category') in
                   ['帽子', '围巾', '领带', '腰带', '手套', '袜子', '眼镜', '手表', '项链', '耳饰', '戒指', '手链']]

    return {
        "weather_summary": suggestion['tips'],
        "quick_picks": {
            "tops": tops[:3],
            "outerwear": outerwear[:2],
            "bottoms": bottoms[:3],
            "dresses": dresses[:2],
            "shoes": shoes[:3],
            "accessories": accessories[:3]
        },
        "suggested_categories": suggested_categories,
        "suggested_seasons": suggested_seasons
    }


def get_image_outfit_recommendation_prompt(weather_info):
    """生成基于图片的AI穿搭推荐prompt"""
    temp = weather_info.get('temperature', 20)
    feels_like = weather_info.get('feels_like', temp)
    weather_text = weather_info.get('weather', '晴')
    humidity = weather_info.get('humidity', 50)
    wind = weather_info.get('wind_dir', '') + weather_info.get('wind_scale', '') + '级'

    return f"""你是一位专业的时尚穿搭顾问，擅长根据服饰的颜色、款式、风格进行搭配。

## 当前天气信息
- 温度: {temp}°C (体感温度: {feels_like}°C)
- 天气: {weather_text}
- 湿度: {humidity}%
- 风力: {wind}

## 你的任务
我会给你展示用户衣橱中的多件服饰图片。每张图片都标注了序号（从1开始）。
请你根据这些实际的服饰图片，考虑：
1. 颜色搭配是否协调（考虑色彩理论：互补色、相近色、中性色搭配）
2. 风格是否统一（休闲、正式、运动、时尚等）
3. 款式是否匹配（版型、长短、宽松度）
4. 是否适合当前天气
5. 整体穿搭的美观度和时尚感

## 要求
1. 提供2-3套完整的穿搭方案
2. 每套方案要包含上装、下装（或连衣裙）、鞋子
3. 可以根据天气和风格添加外套、配饰推荐
4. 说明为什么这样搭配好看

请严格按照以下JSON格式返回推荐结果：

{{
    "weather_summary": "简短的天气总结和穿衣建议",
    "recommendations": [
        {{
            "style": "搭配风格名称",
            "image_indices": [1, 3, 5],
            "color_analysis": "颜色搭配分析，说明为什么这些颜色搭在一起好看",
            "style_analysis": "风格搭配分析",
            "tips": "这套搭配的穿着建议",
            "occasion": "适合的场合",
            "rating": 5
        }}
    ],
    "general_tips": "今日穿搭的总体建议",
    "color_tips": "关于用户衣橱颜色搭配的建议"
}}

注意：
1. image_indices 是图片的序号列表，从1开始计数
2. rating 是搭配美观度评分，1-5分
3. 要基于实际看到的服饰颜色和款式进行推荐，不要凭空想象
4. 只返回JSON，不要有任何解释文字"""


def get_image_outfit_recommendation(weather_info, garments, upload_folder):
    """
    基于图片的AI穿搭推荐（发送实际图片给AI分析）

    Args:
        weather_info: 天气信息字典
        garments: 用户衣橱服饰列表
        upload_folder: 图片上传目录

    Returns:
        dict: 推荐结果
    """
    if not current_app.config.get('AI_ENABLED'):
        return {"error": "AI功能未启用"}

    api_key = current_app.config.get('AI_API_KEY')
    if not api_key:
        return {"error": "AI API密钥未配置"}

    if not garments:
        return {"error": "衣橱为空，请先添加一些服饰"}

    api_url = current_app.config.get('AI_API_URL')
    model = current_app.config.get('AI_MODEL', 'qwen-vl-plus')

    # 转换为字典列表
    garment_list = [g.to_dict() if hasattr(g, 'to_dict') else g for g in garments]

    # 限制图片数量（考虑API限制和成本）
    max_images = 64
    selected_garments = garment_list[:max_images]

    # 构建包含图片的消息内容
    content = []

    # 添加每件服饰的图片，并标注序号
    for idx, garment in enumerate(selected_garments, 1):
        image_path = garment.get('image_path', '')
        if image_path:
            # 构建完整路径
            full_path = os.path.join(upload_folder, os.path.basename(image_path))
            if os.path.exists(full_path):
                try:
                    image_base64 = encode_image_to_base64(full_path)
                    filename = garment.get('image_filename', 'image.jpg')
                    mime_type = get_image_mime_type(filename)

                    # 添加图片序号说明
                    content.append({
                        "type": "text",
                        "text": f"【服饰{idx}】{garment.get('name', '未命名')} - {garment.get('category', '未分类')}"
                    })

                    # 添加图片
                    content.append({
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_base64}"
                        }
                    })
                except Exception as e:
                    current_app.logger.warning(f"Failed to encode image {full_path}: {e}")
                    continue

    if len(content) < 2:
        return {"error": "没有可用的服饰图片"}

    # 添加prompt
    content.append({
        "type": "text",
        "text": get_image_outfit_recommendation_prompt(weather_info)
    })

    try:
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": content
                }
            ],
            "max_tokens": 30000,
            "temperature": 0.7
        }

        response = requests.post(
            api_url,
            headers=headers,
            json=payload,
            timeout=300  # 图片分析需要更长时间
        )

        if response.status_code != 200:
            error_detail = ""
            try:
                error_detail = response.json().get('error', {}).get('message', '')
            except:
                pass
            return {"error": f"AI服务请求失败: {response.status_code} {error_detail}"}

        result = response.json()

        if 'choices' not in result or len(result['choices']) == 0:
            return {"error": "AI返回结果为空"}

        response_content = result['choices'][0]['message']['content']

        # 解析JSON
        response_content = response_content.strip()
        if response_content.startswith('```json'):
            response_content = response_content[7:]
        if response_content.startswith('```'):
            response_content = response_content[3:]
        if response_content.endswith('```'):
            response_content = response_content[:-3]
        response_content = response_content.strip()

        recommendation = json.loads(response_content)

        # 将图片序号映射回实际的服饰信息
        for rec in recommendation.get('recommendations', []):
            indices = rec.get('image_indices', [])
            items = []
            for idx in indices:
                if 1 <= idx <= len(selected_garments):
                    garment = selected_garments[idx - 1]
                    items.append({
                        "garment_id": garment.get('id'),
                        "garment_name": garment.get('name', ''),
                        "category": garment.get('category', ''),
                        "image_path": garment.get('image_path', ''),
                        "role": garment.get('category', '')
                    })
            rec['items'] = items

        recommendation['mode'] = 'image_based'
        recommendation['analyzed_count'] = len(selected_garments)

        return recommendation

    except json.JSONDecodeError as e:
        return {"error": f"AI返回格式解析失败: {str(e)}"}
    except requests.exceptions.Timeout:
        return {"error": "AI服务请求超时，请稍后重试"}
    except requests.exceptions.RequestException as e:
        return {"error": f"AI服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"获取推荐失败: {str(e)}"}
