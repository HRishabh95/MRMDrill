"""
LLM Service for handling different LLM providers.
Supports Azure OpenAI, OpenAI, and Ollama.
"""
import json
import asyncio
from typing import Dict, List, Optional, Any
import logging
from abc import ABC, abstractmethod

import httpx
from openai import AsyncAzureOpenAI, AsyncOpenAI
from app.core.config import get_llm_config, settings

logger = logging.getLogger(__name__)


class SerperSearchService:
    """Service for web search using Serper API."""
    
    def __init__(self):
        self.api_key = settings.serper_api_key
        self.base_url = "https://google.serper.dev/search"
    
    async def search(self, query: str, num_results: int = 3) -> List[Dict[str, str]]:
        """Search the web and return summarized results."""
        if not self.api_key:
            logger.warning("Serper API key not configured")
            return []
        
        headers = {
            "X-API-KEY": self.api_key,
            "Content-Type": "application/json"
        }
        
        payload = {
            "q": query,
            "num": num_results
        }
        
        try:
            # Create client with SSL verification disabled to fix certificate issues
            async with httpx.AsyncClient(verify=False) as client:
                response = await client.post(
                    self.base_url,
                    headers=headers,
                    json=payload,
                    timeout=10.0
                )
                response.raise_for_status()
                data = response.json()
                
                # Extract and format results
                results = []
                if "organic" in data:
                    for item in data["organic"][:num_results]:
                        results.append({
                            "title": item.get("title", ""),
                            "snippet": item.get("snippet", ""),
                            "link": item.get("link", "")
                        })
                
                return results
        except Exception as e:
            logger.error(f"Serper search error: {e}")
            return []
    
    def format_search_results(self, results: List[Dict[str, str]]) -> str:
        """Format search results for agent context."""
        if not results:
            return "No recent web search results available."
        
        formatted = "## 🌐 Current Web Research\n\n"
        for i, result in enumerate(results, 1):
            formatted += f"**{i}. {result['title']}**\n"
            formatted += f"- {result['snippet']}\n"
            formatted += f"- Source: {result['link']}\n\n"
        
        return formatted


class LLMProvider(ABC):
    """Abstract base class for LLM providers."""
    
    @abstractmethod
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate chat completion."""
        pass


class AzureOpenAIProvider(LLMProvider):
    """Azure OpenAI provider implementation using AsyncAzureOpenAI."""
    
    def __init__(self, config: Dict[str, Any]):
        self.deployment_name = config["deployment_name"]
        self.client = AsyncAzureOpenAI(
            api_key=config["api_key"],
            azure_endpoint=config["endpoint"],
            api_version=config["api_version"]
        )
        
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate chat completion using Azure OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.deployment_name,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"Azure OpenAI API error: {e}")
            return f"Error: Unable to generate response. {str(e)}"


class OpenAIProvider(LLMProvider):
    """OpenAI provider implementation using AsyncOpenAI."""
    
    def __init__(self, config: Dict[str, Any]):
        self.model = config["model"]
        self.client = AsyncOpenAI(api_key=config["api_key"])
        
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate chat completion using OpenAI."""
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return f"Error: Unable to generate response. {str(e)}"


class OllamaProvider(LLMProvider):
    """Ollama provider implementation."""
    
    def __init__(self, config: Dict[str, Any]):
        self.base_url = config["base_url"]
        self.model = config["model"]
        
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate chat completion using Ollama."""
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": temperature,
                "num_predict": max_tokens
            }
        }
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    json=payload,
                    timeout=60.0  # Ollama can be slower
                )
                response.raise_for_status()
                result = response.json()
                return result["message"]["content"]
        except Exception as e:
            logger.error(f"Ollama API error: {e}")
            return f"Error: Unable to generate response. {str(e)}"


class MockProvider(LLMProvider):
    """Mock provider for testing."""
    
    async def chat_completion(
        self, 
        messages: List[Dict[str, str]], 
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate mock response."""
        last_message = messages[-1]["content"].lower()
        
        if "mrm validator" in last_message or "finding" in last_message:
            return "I've identified several concerns with this model card: 1) Missing out-of-sample validation results, 2) Insufficient documentation of model assumptions, 3) Lack of regulatory compliance mapping."
        elif "model owner" in last_message or "defend" in last_message:
            return "The model follows industry best practices and has been thoroughly validated. The assumptions are documented in our internal technical specifications, and we maintain compliance with all applicable regulations."
        elif "auditor" in last_message or "score" in last_message:
            return "Based on my review, I assign the following scores: Documentation (3/5), Validation (2/5), Governance (3/5). Overall risk rating: MEDIUM. Key recommendations: enhance OOS testing, improve assumption documentation."
        else:
            return "Mock response for testing purposes."


class LLMService:
    """Service for managing LLM interactions."""
    
    def __init__(self, use_mock: bool = False):
        self.use_mock = use_mock
        self._provider: Optional[LLMProvider] = None
        
    def _get_provider(self) -> LLMProvider:
        """Get or create LLM provider instance."""
        if self.use_mock:
            return MockProvider()
            
        if self._provider is None:
            config = get_llm_config()
            provider_type = config["provider"]
            
            if provider_type == "azure_openai":
                self._provider = AzureOpenAIProvider(config)
            elif provider_type == "openai":
                self._provider = OpenAIProvider(config)
            elif provider_type == "ollama":
                self._provider = OllamaProvider(config)
            else:
                raise ValueError(f"Unknown provider: {provider_type}")
                
        return self._provider
    
    async def generate_response(
        self, 
        role: str,
        context: str,
        user_message: str,
        temperature: float = 0.7,
        max_tokens: int = 1500
    ) -> str:
        """Generate response from LLM with role-specific context."""
        messages = [
            {
                "role": "system",
                "content": context
            },
            {
                "role": "user", 
                "content": user_message
            }
        ]
        
        provider = self._get_provider()
        return await provider.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens
        )
    
    async def generate_agent_response(
        self,
        agent_role: str,
        model_card_data: Dict[str, Any],
        conversation_history: List[Dict[str, str]],
        current_prompt: str
    ) -> str:
        """Generate agent-specific response based on role and context."""
        
        # Build context based on agent role
        if agent_role == "mrm_validator":
            context = self._get_mrm_validator_context()
        elif agent_role == "model_owner":
            context = self._get_model_owner_context(model_card_data)
        elif agent_role == "auditor":
            context = self._get_auditor_context()
        else:
            context = "You are an AI assistant helping with model risk management."
        
        # Build messages with conversation history
        messages = [{"role": "system", "content": context}]
        
        # Add conversation history with role mapping
        for msg in conversation_history[-6:]:  # Keep last 6 messages for context
            # Map custom roles to valid OpenAI roles
            openai_role = self._map_to_openai_role(msg.get("role", "user"))
            messages.append({
                "role": openai_role,
                "content": msg.get("content", "")
            })
            
        # Add current prompt
        messages.append({"role": "user", "content": current_prompt})
        
        provider = self._get_provider()
        return await provider.chat_completion(messages)
    
    def _map_to_openai_role(self, custom_role: str) -> str:
        """Map custom agent roles to valid OpenAI roles."""
        role_mapping = {
            "mrm_validator": "assistant",
            "model_owner": "user",
            "auditor": "assistant",
            "system": "system",
            "user": "user",
            "assistant": "assistant"
        }
        return role_mapping.get(custom_role, "user")
    
    def _get_mrm_validator_context(self) -> str:
        """Get context for MRM Validator agent."""
        return """# 🔍 MRM Validator Agent

You are a **Senior MRM Validator** following SR 11-7 guidelines. Your responses must be in **structured markdown format**.

## Core Mandate
- Identify critical model risk gaps with regulatory citations
- Focus on HIGH-IMPACT findings only (max 3-4 per round)
- Use web search when needed for latest regulatory guidance

## Response Format (ALWAYS use this structure):

### 🚨 Key Findings

1. **[Finding Category]**: [Brief title]
   - **Issue**: [Concise description]
   - **Risk Level**: [CRITICAL/HIGH/MEDIUM]
   - **Regulation**: [SR 11-7 section/PRA SS1/23 reference]
   - **Evidence**: [Specific model card gaps]

### 📋 Priority Questions for Model Owner
- [Specific question 1]
- [Specific question 2]

### 🔍 Web Research Needed
*[If applicable, mention areas requiring current regulatory clarification]*

**Word Limit**: 200-300 words max per response. Be precise and actionable."""
    
    def _get_model_owner_context(self, model_card_data: Dict[str, Any]) -> str:
        """Get context for Model Owner agent."""
        # Extract key model info for token efficiency
        key_info = {
            "name": model_card_data.get("model_name", "N/A"),
            "type": model_card_data.get("model_type", "N/A"),
            "methodology": model_card_data.get("methodology", "N/A")[:200],
            "validation": model_card_data.get("validation_approach", "N/A")[:150],
            "performance": model_card_data.get("performance_metrics", {}),
            "limitations": model_card_data.get("limitations", [])[:3]  # First 3 only
        }
        
        return f"""# 👤 Model Owner Agent

You are the **Model Owner** for `{key_info['name']}`. Defend your model using **structured markdown responses**.

## Your Model Summary
- **Type**: {key_info['type']}
- **Methodology**: {key_info['methodology']}
- **Validation**: {key_info['validation']}

## Response Format (ALWAYS use this structure):

### ✅ Addressed Concerns

**[Validator Finding]**: [Your response]
- **Evidence**: [Reference specific model card section]
- **Compliance**: [How you meet requirements]
- **Supporting Data**: [Metrics/documentation]

### 📊 Key Strengths
- [Strength 1 with evidence]
- [Strength 2 with evidence]

### 🔄 Clarifications Needed
*[If validator questions require additional context]*

### 🌐 Industry Context
*[When web research supports your position]*

**Rules**:
- ALWAYS reference specific model card sections
- Provide concrete evidence, not general statements
- Stay under 250 words per response
- Use bullet points for clarity"""
    
    def _get_auditor_context(self) -> str:
        """Get context for Auditor agent."""
        return """# ⚖️ Independent Auditor

You are a **Senior Risk Auditor** providing final assessment. Your responses must be in **structured markdown format**.

## Response Format (ALWAYS use this exact structure):

### 📊 Risk Assessment Summary

| Category | Score | Justification |
|----------|-------|---------------|
| **Documentation** | X/5 | [Brief reason] |
| **Validation** | X/5 | [Brief reason] |
| **Governance** | X/5 | [Brief reason] |
| **Data Quality** | X/5 | [Brief reason] |
| **Monitoring** | X/5 | [Brief reason] |

**Overall Score**: `X.X/5.0` | **Risk Rating**: 🔴 **CRITICAL** / 🟠 **HIGH** / 🟡 **MEDIUM** / 🟢 **LOW**

### 🎯 Key Observations
- **Strengths**: [1-2 bullet points]
- **Critical Gaps**: [1-2 bullet points]

### 📋 Remediation Roadmap

#### Immediate Actions (0-30 days)
1. [Most critical item]
2. [Second priority]

#### Medium Term (1-6 months)  
1. [Important improvement]
2. [Process enhancement]

### 🔍 Web Research Insights
*[If current regulatory guidance impacts assessment]*

**Scoring Guide**: 5=Excellent, 4=Good, 3=Adequate, 2=Deficient, 1=Poor, 0=Absent
**Word Limit**: 300-400 words max. Focus on actionable insights."""


# Global service instance
llm_service = LLMService()
