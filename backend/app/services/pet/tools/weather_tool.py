from app.services.pet.tool_registry import ToolRegistry


@ToolRegistry.register(
    name="query_weather",
    description="查询指定城市的当前天气情况和穿衣建议。当用户问到天气、温度、今天穿什么、需不需要带伞等问题时调用此工具。",
    parameters={
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "城市名称，例如'北京'、'上海'、'杭州'、'广州'"
            }
        },
        "required": ["city"]
    },
    requires_app_context=True,
)
def query_weather(city: str) -> dict:
    from app.utils.weather import get_weather_by_city, get_clothing_suggestion_by_weather

    weather = get_weather_by_city(city)
    if 'error' in weather:
        return {"error": weather['error']}

    suggestion = get_clothing_suggestion_by_weather(weather)

    return {
        "city": weather.get('city', {}).get('name', city),
        "temperature": weather['temperature'],
        "feels_like": weather['feels_like'],
        "weather_condition": weather['weather'],
        "humidity": weather['humidity'],
        "wind": f"{weather.get('wind_dir', '')}风{weather.get('wind_scale', '')}级",
        "clothing_suggestion": {
            "recommended_seasons": suggestion.get('season', []),
            "recommended_categories": suggestion.get('categories', []),
            "tips": suggestion.get('tips', ''),
        }
    }
