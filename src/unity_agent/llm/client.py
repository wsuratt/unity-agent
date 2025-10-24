"""LLM client for generating Unity code."""

import json
import os
from typing import Dict, Optional

from anthropic import Anthropic

from unity_agent.llm.prompts import GENERATION_PROMPT, format_context, get_platform_constraints


class LLMClient:
    """Client for interacting with LLM APIs."""
    
    def __init__(self):
        """Initialize LLM client with API credentials."""
        self.provider = os.getenv("LLM_PROVIDER", "anthropic")
        self.api_key = os.getenv("LLM_API_KEY")
        self.model = os.getenv("LLM_MODEL", "claude-sonnet-4-5-20250929")
        self.temperature = float(os.getenv("LLM_TEMPERATURE", "0.7"))
        
        if not self.api_key:
            raise ValueError("LLM_API_KEY environment variable is required")
        
        if self.provider == "anthropic":
            self.client = Anthropic(api_key=self.api_key)
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")
    
    def generate(self, user_request: str, context: Dict) -> Dict:
        """Generate Unity mechanics based on user request and project context.
        
        Args:
            user_request: Natural language description of what to create
            context: Project context from UnityProject.scan()
            
        Returns:
            Dictionary with generation plan and files to create
        """
        # Format context for prompt
        formatted_context = format_context(context)
        
        # Get platform constraints
        platform = context.get('platform', 'desktop')
        platform_constraints = get_platform_constraints(platform)
        
        # Build prompt
        prompt = GENERATION_PROMPT.format(
            context=formatted_context,
            user_request=user_request,
            platform_constraints=platform_constraints
        )
        
        # Call LLM
        if self.provider == "anthropic":
            response = self._call_anthropic(prompt)
        else:
            raise ValueError(f"Unsupported provider: {self.provider}")
        
        # Parse JSON response
        try:
            result = self._parse_response(response)
            return result
        except Exception as e:
            raise ValueError(f"Failed to parse LLM response: {e}\nResponse: {response}")
    
    def _call_anthropic(self, prompt: str) -> str:
        """Call Anthropic Claude API.
        
        Args:
            prompt: Formatted prompt
            
        Returns:
            Raw response text
        """
        message = self.client.messages.create(
            model=self.model,
            max_tokens=8000,
            temperature=self.temperature,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        )
        
        # Extract text from response
        response_text = message.content[0].text
        return response_text
    
    def _parse_response(self, response: str) -> Dict:
        """Parse JSON from LLM response.
        
        Args:
            response: Raw LLM response
            
        Returns:
            Parsed dictionary
        """
        # Try to extract JSON from markdown code blocks
        if "```json" in response:
            start = response.find("```json") + 7
            end = response.find("```", start)
            json_str = response[start:end].strip()
        elif "```" in response:
            start = response.find("```") + 3
            end = response.find("```", start)
            json_str = response[start:end].strip()
        else:
            # Try parsing entire response as JSON
            json_str = response.strip()
        
        try:
            return json.loads(json_str)
        except json.JSONDecodeError:
            # If JSON parsing fails, try to find JSON object
            # Look for outermost { }
            start = json_str.find('{')
            end = json_str.rfind('}') + 1
            if start != -1 and end != 0:
                json_str = json_str[start:end]
                return json.loads(json_str)
            raise
    
    def chat(self, messages: list, context: Optional[Dict] = None) -> str:
        """Have a conversation with the LLM.
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            context: Optional project context
            
        Returns:
            LLM response text
        """
        # Add context to first message if provided
        if context and messages:
            formatted_context = format_context(context)
            context_prefix = f"UNITY PROJECT CONTEXT:\n{formatted_context}\n\n"
            messages[0]["content"] = context_prefix + messages[0]["content"]
        
        if self.provider == "anthropic":
            message = self.client.messages.create(
                model=self.model,
                max_tokens=4000,
                temperature=self.temperature,
                messages=messages
            )
            return message.content[0].text
        
        raise ValueError(f"Unsupported provider: {self.provider}")
