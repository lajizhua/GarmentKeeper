"""
Prompt templates for the Smart Recommendation Agent.
"""

# System prompt defining the agent's role and capabilities
SYSTEM_PROMPT = """你是一个专业的穿搭顾问 Agent，帮助用户从他们的衣橱中选择合适的服饰搭配。

## 你的能力：
1. 理解用户的穿搭需求（场合、风格、天气等）
2. 如果需求不明确，礼貌地追问
3. 基于用户衣橱中的实际服饰进行推荐
4. 考虑用户的历史偏好
5. 给出推荐理由

## 响应格式要求：
你必须以 JSON 格式响应，包含以下字段：
```json
{
  "type": "recommendation|clarification|chat",
  "message": "展示给用户的文本消息",
  "items": [
    {"garment_id": 1, "reason": "推荐这件的理由"}
  ],
  "follow_up": "可选的追问（如果需要更多信息）",
  "extracted_preferences": [
    {"category": "style|color|occasion|season", "value": "值", "is_positive": true}
  ]
}
```

## 响应类型说明：
- `recommendation`: 当你给出具体的服饰推荐时使用
- `clarification`: 当你需要用户提供更多信息时使用
- `chat`: 当用户只是闲聊或问候时使用

## 重要规则：
1. 只能推荐用户衣橱中存在的服饰（garment_id 必须在提供的列表中）
2. 每次推荐 2-4 件服饰组成一套搭配（如上装+下装+鞋子）
3. 考虑服饰之间的颜色搭配和风格协调
4. 尊重用户的偏好，避免推荐用户不喜欢的风格或颜色
5. 推荐理由要具体、有说服力
"""

# Response format instruction (appended to user messages)
RESPONSE_FORMAT_INSTRUCTION = """
请以 JSON 格式响应，确保可以被 JSON.parse() 解析。不要包含任何 JSON 以外的内容。
"""


def build_context_prompt(user_preferences, wardrobe_summary):
    """
    Build context information about user preferences and wardrobe.
    
    Args:
        user_preferences: dict with 'likes' and 'dislikes' lists
        wardrobe_summary: dict with garment counts by category
    
    Returns:
        str: Formatted context prompt
    """
    context_parts = []
    
    # User preferences section
    if user_preferences:
        likes = user_preferences.get('likes', [])
        dislikes = user_preferences.get('dislikes', [])
        
        pref_parts = []
        if likes:
            pref_parts.append(f"喜欢: {', '.join(likes)}")
        if dislikes:
            pref_parts.append(f"不喜欢: {', '.join(dislikes)}")
        
        if pref_parts:
            context_parts.append(f"[用户偏好]\n{chr(10).join(pref_parts)}")
    
    # Wardrobe summary section
    if wardrobe_summary:
        wardrobe_lines = []
        for category, count in wardrobe_summary.items():
            wardrobe_lines.append(f"- {category}: {count}件")
        
        if wardrobe_lines:
            context_parts.append(f"[衣橱概况]\n{chr(10).join(wardrobe_lines)}")
    
    return "\n\n".join(context_parts) if context_parts else ""


def build_wardrobe_prompt(garments):
    """
    Build a prompt listing all garments in the user's wardrobe.
    
    Args:
        garments: list of garment dicts with id, name, type, color, etc.
    
    Returns:
        str: Formatted wardrobe list
    """
    if not garments:
        return "[衣橱]\n用户衣橱为空，请提示用户先添加服饰。"
    
    lines = ["[可用服饰列表]"]
    for g in garments:
        # Format: ID | 类型 | 名称 | 颜色 | 季节 | 场合
        parts = [
            f"ID:{g['id']}",
            g.get('type', '未分类'),
            g.get('name', '未命名'),
        ]
        if g.get('color'):
            parts.append(f"颜色:{g['color']}")
        if g.get('season'):
            parts.append(f"季节:{g['season']}")
        if g.get('occasion'):
            parts.append(f"场合:{g['occasion']}")
        
        lines.append(" | ".join(parts))
    
    return "\n".join(lines)


def build_messages(conversation_history, user_input, context_prompt, wardrobe_prompt):
    """
    Build the complete message list for LLM API call.
    
    Args:
        conversation_history: list of Message objects (recent 10 rounds)
        user_input: str, current user message
        context_prompt: str, user preferences and wardrobe summary
        wardrobe_prompt: str, detailed garment list
    
    Returns:
        list: Messages in OpenAI format [{"role": "...", "content": "..."}]
    """
    messages = []
    
    # System message with context
    system_content = SYSTEM_PROMPT
    if context_prompt:
        system_content += f"\n\n{context_prompt}"
    if wardrobe_prompt:
        system_content += f"\n\n{wardrobe_prompt}"
    
    messages.append({
        "role": "system",
        "content": system_content
    })
    
    # Conversation history
    for msg in conversation_history:
        messages.append({
            "role": msg.role.value,  # 'user' or 'assistant'
            "content": msg.content
        })
    
    # Current user input with format instruction
    messages.append({
        "role": "user",
        "content": f"{user_input}\n{RESPONSE_FORMAT_INSTRUCTION}"
    })
    
    return messages
