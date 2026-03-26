import base64
import json
import requests
from flask import current_app

# 预设的服饰分类列表
GARMENT_CATEGORIES = [
    # 上装
    "T恤", "衬衫", "Polo衫", "卫衣", "毛衣", "针织衫", "背心", "吊带",
    # 外套
    "西装", "夹克", "牛仔外套", "风衣", "大衣", "羽绒服", "棉服", "皮衣", "开衫", "马甲", "冲锋衣",
    # 下装
    "牛仔裤", "休闲裤", "西裤", "运动裤", "短裤", "半身裙", "连衣裙", "打底裤",
    # 鞋靴
    "运动鞋", "休闲鞋", "皮鞋", "帆布鞋", "凉鞋", "拖鞋", "靴子", "高跟鞋",
    # 配饰
    "帽子", "围巾", "领带", "腰带", "手套", "袜子", "眼镜", "手表", "项链", "耳饰", "戒指", "手链",
    # 包袋
    "双肩包", "单肩包", "手提包", "斜挎包", "钱包", "公文包",
    # 内衣/家居
    "内衣", "内裤", "睡衣", "家居服", "浴袍",
    # 运动
    "运动上衣", "运动内衣", "瑜伽服", "泳装",
    # 套装
    "西装套装", "运动套装", "休闲套装",
    # 其他
    "其他"
]

SEASONS = ["春", "夏", "秋", "冬", "四季"]

def get_ai_analysis_prompt():
    """获取AI分析的prompt"""
    categories_str = "、".join(GARMENT_CATEGORIES)

    return f"""你是一个专业的服饰分析助手。请仔细分析图片中的服饰，并提取以下信息。

请严格按照JSON格式返回分析结果，不要包含任何其他内容：

{{
    "name": "服饰名称，简洁描述，如：黑色圆领T恤、蓝色牛仔外套",
    "category": "服饰分类，必须从以下选项中选择一个：{categories_str}",
    "season": "适合穿着的季节，必须从以下选项中选择：春、夏、秋、冬、四季",
    "brand": "如果能识别出品牌则填写，否则留空字符串",
    "color": "主要颜色",
    "style": "风格描述，如：休闲、正式、运动、时尚等",
    "material": "如果能识别出材质则填写，如：棉、羊毛、聚酯纤维等，否则留空",
    "features": "服饰特点描述，简短说明款式特征"
}}

注意事项：
1. name 要简洁明了，包含颜色和款式特点
2. category 必须严格从给定选项中选择，选择最匹配的一个
3. season 根据服饰的厚度、材质判断适合的季节
4. 如果图片不是服饰或无法识别，返回 {{"error": "无法识别图片中的服饰"}}
5. 只返回JSON，不要有任何解释文字"""


def encode_image_to_base64(image_path):
    """将图片编码为base64"""
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode("utf-8")


def get_image_mime_type(filename):
    """获取图片的MIME类型"""
    ext = filename.lower().split('.')[-1]
    mime_types = {
        'jpg': 'image/jpeg',
        'jpeg': 'image/jpeg',
        'png': 'image/png',
        'gif': 'image/gif',
        'webp': 'image/webp'
    }
    return mime_types.get(ext, 'image/jpeg')


def analyze_garment_image(image_path, filename):
    """
    使用AI模型分析服饰图片

    Args:
        image_path: 图片文件路径
        filename: 原始文件名

    Returns:
        dict: 分析结果，包含name, category, season等字段
              如果分析失败，返回 {"error": "错误信息"}
    """
    # 检查AI是否启用
    if not current_app.config.get('AI_ENABLED'):
        return {"error": "AI分析功能未启用"}

    api_key = current_app.config.get('AI_API_KEY')
    if not api_key:
        return {"error": "AI API密钥未配置"}

    api_url = current_app.config.get('AI_API_URL')
    model = current_app.config.get('AI_MODEL')

    try:
        # 编码图片
        image_base64 = encode_image_to_base64(image_path)
        mime_type = get_image_mime_type(filename)

        # 构建请求
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        payload = {
            "model": model,
            "messages": [
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:{mime_type};base64,{image_base64}"
                            }
                        },
                        {
                            "type": "text",
                            "text": get_ai_analysis_prompt()
                        }
                    ]
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.3
        }

        # 发送请求
        response = requests.post(
            api_url,
            headers=headers,
            json=payload,
            timeout=30
        )

        if response.status_code != 200:
            return {"error": f"AI服务请求失败: {response.status_code}"}

        result = response.json()

        # 解析响应
        if 'choices' not in result or len(result['choices']) == 0:
            return {"error": "AI返回结果为空"}

        content = result['choices'][0]['message']['content']

        # 尝试解析JSON
        # 有时模型会返回带有```json标记的内容
        content = content.strip()
        if content.startswith('```json'):
            content = content[7:]
        if content.startswith('```'):
            content = content[3:]
        if content.endswith('```'):
            content = content[:-3]
        content = content.strip()

        analysis = json.loads(content)

        # 验证并修正分类
        if 'category' in analysis and analysis['category'] not in GARMENT_CATEGORIES:
            # 尝试找到最接近的分类
            analysis['category'] = find_closest_category(analysis['category'])

        # 验证并修正季节
        if 'season' in analysis and analysis['season'] not in SEASONS:
            analysis['season'] = "四季"

        return analysis

    except json.JSONDecodeError as e:
        return {"error": f"AI返回格式解析失败: {str(e)}"}
    except requests.exceptions.Timeout:
        return {"error": "AI服务请求超时"}
    except requests.exceptions.RequestException as e:
        return {"error": f"AI服务请求异常: {str(e)}"}
    except Exception as e:
        return {"error": f"AI分析异常: {str(e)}"}


def find_closest_category(category):
    """找到最接近的分类"""
    # 简单的关键词匹配
    category_lower = category.lower()

    for cat in GARMENT_CATEGORIES:
        if cat in category or category in cat:
            return cat

    # 关键词映射
    keyword_mapping = {
        "t恤": "T恤", "tee": "T恤", "短袖": "T恤",
        "衬衣": "衬衫", "shirt": "衬衫",
        "外套": "夹克", "jacket": "夹克",
        "裤": "休闲裤", "pants": "休闲裤",
        "裙": "半身裙", "dress": "连衣裙",
        "鞋": "休闲鞋", "shoes": "休闲鞋",
        "包": "单肩包", "bag": "单肩包",
    }

    for keyword, mapped_cat in keyword_mapping.items():
        if keyword in category_lower:
            return mapped_cat

    return "其他"
