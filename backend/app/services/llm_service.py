"""
LLM Service for OpenAI-compatible API calls.
Supports timeout, retry, and error handling.
"""
import os
import json
import time
import logging
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

import openai
from openai import OpenAI, APIError, APITimeoutError, APIConnectionError

logger = logging.getLogger(__name__)


# ============================================
# Custom Exceptions
# ============================================

class LLMServiceError(Exception):
    """Base exception for LLM service errors."""
    pass


class LLMTimeoutError(LLMServiceError):
    """Raised when LLM request times out."""
    pass


class LLMResponseError(LLMServiceError):
    """Raised when LLM response is invalid."""
    pass


# ============================================
# Response Data Classes
# ============================================

@dataclass
class RecommendationItem:
    """Single recommendation item."""
    garment_id: int
    reason: str


@dataclass
class ExtractedPreference:
    """Preference extracted from conversation."""
    category: str  # style, color, occasion, season
    value: str
    is_positive: bool


@dataclass
class AgentResponse:
    """Structured response from the agent."""
    type: str  # recommendation, clarification, chat
    message: str
    items: List[RecommendationItem]
    follow_up: Optional[str]
    extracted_preferences: List[ExtractedPreference]
    raw_response: str  # Original LLM output


# ============================================
# LLM Service
# ============================================

class LLMService:
    """Service for interacting with OpenAI-compatible LLM APIs."""
    
    # Configuration from environment
    _client: Optional[OpenAI] = None
    
    @classmethod
    def get_client(cls) -> OpenAI:
        """Get or create OpenAI client."""
        if cls._client is None:
            api_key = os.getenv('OPENAI_API_KEY')
            base_url = os.getenv('OPENAI_API_BASE', 'https://api.openai.com/v1')
            
            if not api_key:
                raise LLMServiceError("OPENAI_API_KEY environment variable is not set")
            
            cls._client = OpenAI(
                api_key=api_key,
                base_url=base_url
            )
        return cls._client
    
    @classmethod
    def get_model(cls) -> str:
        """Get configured model name."""
        return os.getenv('OPENAI_MODEL', 'gpt-3.5-turbo')
    
    @classmethod
    def get_timeout(cls) -> int:
        """Get configured timeout in seconds."""
        return int(os.getenv('LLM_TIMEOUT', '60'))
    
    @classmethod
    def chat_completion(
        cls,
        messages: List[Dict[str, str]],
        timeout: Optional[int] = None,
        max_retries: int = 2
    ) -> str:
        """
        Make a chat completion request with retry logic.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            timeout: Request timeout in seconds (default from env)
            max_retries: Maximum number of retries (default 2)
        
        Returns:
            str: The assistant's response content
        
        Raises:
            LLMTimeoutError: If request times out after retries
            LLMServiceError: If service is unavailable
        """
        if timeout is None:
            timeout = cls.get_timeout()
        
        client = cls.get_client()
        model = cls.get_model()
        
        last_error = None
        
        for attempt in range(max_retries + 1):
            try:
                start_time = time.time()
                
                logger.info(f"LLM request attempt {attempt + 1}/{max_retries + 1}")
                
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    timeout=timeout,
                    temperature=0.7
                )
                
                elapsed = time.time() - start_time
                logger.info(f"LLM response received in {elapsed:.2f}s")
                
                content = response.choices[0].message.content
                return content
                
            except APITimeoutError as e:
                last_error = e
                logger.warning(f"LLM timeout on attempt {attempt + 1}: {e}")
                if attempt < max_retries:
                    # Exponential backoff
                    wait_time = (2 ** attempt) * 1
                    logger.info(f"Retrying in {wait_time}s...")
                    time.sleep(wait_time)
                    
            except APIConnectionError as e:
                last_error = e
                logger.error(f"LLM connection error: {e}")
                raise LLMServiceError(f"Failed to connect to LLM service: {e}")
                
            except APIError as e:
                last_error = e
                logger.error(f"LLM API error: {e}")
                raise LLMServiceError(f"LLM API error: {e}")
                
            except Exception as e:
                last_error = e
                logger.error(f"Unexpected LLM error: {e}")
                raise LLMServiceError(f"Unexpected error: {e}")
        
        # All retries exhausted
        raise LLMTimeoutError(f"LLM request timed out after {max_retries + 1} attempts: {last_error}")
    
    @classmethod
    def parse_agent_response(
        cls,
        llm_output: str,
        valid_garment_ids: Optional[List[int]] = None
    ) -> AgentResponse:
        """
        Parse LLM output into structured AgentResponse.
        
        Args:
            llm_output: Raw string output from LLM
            valid_garment_ids: List of valid garment IDs for validation
        
        Returns:
            AgentResponse: Structured response object
        """
        raw_response = llm_output
        
        # Try to extract JSON from the response
        json_str = llm_output.strip()
        
        # Handle markdown code blocks
        if '```json' in json_str:
            start = json_str.find('```json') + 7
            end = json_str.find('```', start)
            if end > start:
                json_str = json_str[start:end].strip()
        elif '```' in json_str:
            start = json_str.find('```') + 3
            end = json_str.find('```', start)
            if end > start:
                json_str = json_str[start:end].strip()
        
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            logger.warning(f"Failed to parse LLM response as JSON: {e}")
            # Fallback: treat as plain text chat response
            return AgentResponse(
                type='chat',
                message=llm_output,
                items=[],
                follow_up=None,
                extracted_preferences=[],
                raw_response=raw_response
            )
        
        # Extract response type
        response_type = data.get('type', 'chat')
        if response_type not in ('recommendation', 'clarification', 'chat'):
            response_type = 'chat'
        
        # Extract message
        message = data.get('message', '')
        
        # Extract recommendation items
        items = []
        for item in data.get('items', []):
            garment_id = item.get('garment_id')
            reason = item.get('reason', '')
            
            if garment_id is None:
                continue
            
            # Validate garment ID if list provided
            if valid_garment_ids and garment_id not in valid_garment_ids:
                logger.warning(f"Invalid garment_id {garment_id} in recommendation")
                continue
            
            items.append(RecommendationItem(
                garment_id=int(garment_id),
                reason=reason
            ))
        
        # Extract follow-up question
        follow_up = data.get('follow_up')
        
        # Extract preferences
        preferences = []
        for pref in data.get('extracted_preferences', []):
            category = pref.get('category', '')
            value = pref.get('value', '')
            is_positive = pref.get('is_positive', True)
            
            if category and value:
                preferences.append(ExtractedPreference(
                    category=category,
                    value=value,
                    is_positive=is_positive
                ))
        
        return AgentResponse(
            type=response_type,
            message=message,
            items=items,
            follow_up=follow_up,
            extracted_preferences=preferences,
            raw_response=raw_response
        )
