"""
Multi-provider LLM abstraction for App-Builder.

Provides a unified interface for different LLM providers,
allowing easy switching between Groq, OpenAI, and other providers.
"""

import logging
from abc import ABC, abstractmethod
from typing import Any, TypeVar

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel

from agent.config import settings

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class LLMProvider(ABC):
    """
    Abstract base class for LLM providers.

    All provider implementations must implement invoke and invoke_structured methods.
    """

    def __init__(self, model: str | None = None):
        """
        Initialize the provider.

        Args:
            model: Optional model name override.
        """
        self.model_name = model or settings.llm_model
        self._llm: BaseChatModel | None = None

    @property
    @abstractmethod
    def llm(self) -> BaseChatModel:
        """Get the underlying LLM instance."""
        pass

    @abstractmethod
    def invoke(self, prompt: str) -> Any:
        """
        Invoke the LLM with a prompt.

        Args:
            prompt: The prompt to send.

        Returns:
            LLM response.
        """
        pass

    @abstractmethod
    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """
        Invoke the LLM and parse response into a structured schema.

        Args:
            prompt: The prompt to send.
            schema: Pydantic model class for structured output.

        Returns:
            Parsed response as schema instance.
        """
        pass


class GroqProvider(LLMProvider):
    """Groq LLM provider using LangChain."""

    @property
    def llm(self) -> BaseChatModel:
        """Get or create the Groq LLM instance."""
        if self._llm is None:
            try:
                from langchain_groq import ChatGroq

                self._llm = ChatGroq(model=self.model_name)
                logger.info(f"Initialized Groq provider with model: {self.model_name}")
            except ImportError:
                raise ImportError("langchain-groq is required for Groq provider")
        return self._llm

    def invoke(self, prompt: str) -> Any:
        """Invoke Groq LLM with a prompt."""
        return self.llm.invoke(prompt)

    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """Invoke Groq LLM and parse into structured schema."""
        response = self.llm.with_structured_output(schema).invoke(prompt)
        if response is None:
            raise ValueError(f"LLM did not return a valid {schema.__name__}")
        return response


class OpenAIProvider(LLMProvider):
    """OpenAI LLM provider using LangChain."""

    def __init__(self, model: str | None = None):
        """Initialize OpenAI provider with appropriate model default."""
        super().__init__(model or "gpt-4o")

    @property
    def llm(self) -> BaseChatModel:
        """Get or create the OpenAI LLM instance."""
        if self._llm is None:
            try:
                from langchain_openai import ChatOpenAI

                self._llm = ChatOpenAI(model=self.model_name)
                logger.info(f"Initialized OpenAI provider with model: {self.model_name}")
            except ImportError:
                raise ImportError("langchain-openai is required for OpenAI provider")
        return self._llm

    def invoke(self, prompt: str) -> Any:
        """Invoke OpenAI LLM with a prompt."""
        return self.llm.invoke(prompt)

    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """Invoke OpenAI LLM and parse into structured schema."""
        response = self.llm.with_structured_output(schema).invoke(prompt)
        if response is None:
            raise ValueError(f"LLM did not return a valid {schema.__name__}")
        return response


class AnthropicProvider(LLMProvider):
    """Anthropic (Claude) LLM provider using LangChain."""

    def __init__(self, model: str | None = None):
        """Initialize Anthropic provider with appropriate model default."""
        super().__init__(model or "claude-3-5-sonnet-20241022")

    @property
    def llm(self) -> BaseChatModel:
        """Get or create the Anthropic LLM instance."""
        if self._llm is None:
            try:
                from langchain_anthropic import ChatAnthropic

                self._llm = ChatAnthropic(model=self.model_name)
                logger.info(f"Initialized Anthropic provider with model: {self.model_name}")
            except ImportError:
                raise ImportError("langchain-anthropic is required for Anthropic provider")
        return self._llm

    def invoke(self, prompt: str) -> Any:
        """Invoke Anthropic LLM with a prompt."""
        return self.llm.invoke(prompt)

    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """Invoke Anthropic LLM and parse into structured schema."""
        response = self.llm.with_structured_output(schema).invoke(prompt)
        if response is None:
            raise ValueError(f"LLM did not return a valid {schema.__name__}")
        return response


class GeminiProvider(LLMProvider):
    """Google Gemini LLM provider using LangChain."""

    def __init__(self, model: str | None = None):
        """Initialize Gemini provider with appropriate model default."""
        super().__init__(model or "gemini-1.5-flash")

    @property
    def llm(self) -> BaseChatModel:
        """Get or create the Gemini LLM instance."""
        if self._llm is None:
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI

                # Get API key from settings
                api_key = settings.google_api_key
                if not api_key:
                    raise ValueError("GOOGLE_API_KEY or APP_BUILDER_GOOGLE_API_KEY must be set")

                self._llm = ChatGoogleGenerativeAI(
                    model=self.model_name,
                    google_api_key=api_key,
                )
                logger.info(f"Initialized Gemini provider with model: {self.model_name}")
            except ImportError as exc:
                raise ImportError("langchain-google-genai is required for Gemini provider") from exc
        return self._llm

    def invoke(self, prompt: str) -> Any:
        """Invoke Gemini LLM with a prompt."""
        return self.llm.invoke(prompt)

    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """Invoke Gemini LLM and parse into structured schema."""
        response = self.llm.with_structured_output(schema).invoke(prompt)
        if response is None:
            raise ValueError(f"LLM did not return a valid {schema.__name__}")
        return response


class OpenRouterProvider(LLMProvider):
    """OpenRouter LLM provider using LangChain (OpenAI-compatible API)."""

    def __init__(self, model: str | None = None):
        """Initialize OpenRouter provider with appropriate model default."""
        # Default to Qwen3 Coder - free and optimized for coding tasks
        super().__init__(model or "qwen/qwen3-coder:free")

    @property
    def llm(self) -> BaseChatModel:
        """Get or create the OpenRouter LLM instance."""
        if self._llm is None:
            try:
                from langchain_openai import ChatOpenAI
                import os
                
                # Check both possible env var names
                api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("APP_BUILDER_OPENROUTER_API_KEY")
                if not api_key:
                    raise ValueError("OPENROUTER_API_KEY or APP_BUILDER_OPENROUTER_API_KEY environment variable not set")
                
                self._llm = ChatOpenAI(
                    model=self.model_name,
                    openai_api_key=api_key,
                    openai_api_base="https://openrouter.ai/api/v1",
                )
                logger.info(f"Initialized OpenRouter provider with model: {self.model_name}")
            except ImportError:
                raise ImportError("langchain-openai is required for OpenRouter provider")
        return self._llm

    def invoke(self, prompt: str) -> Any:
        """Invoke OpenRouter LLM with a prompt."""
        return self.llm.invoke(prompt)

    def invoke_structured(self, prompt: str, schema: type[T]) -> T:
        """Invoke OpenRouter LLM and parse into structured schema."""
        response = self.llm.with_structured_output(schema).invoke(prompt)
        if response is None:
            raise ValueError(f"LLM did not return a valid {schema.__name__}")
        return response


# Provider registry
PROVIDERS: dict[str, type[LLMProvider]] = {
    "groq": GroqProvider,
    "openai": OpenAIProvider,
    "openrouter": OpenRouterProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "google": GeminiProvider,  # Alias
}


def get_provider(
    name: str | None = None,
    model: str | None = None,
) -> LLMProvider:
    """
    Factory function to get an LLM provider instance.

    Args:
        name: Provider name (groq, openai, anthropic). Defaults to settings.llm_provider.
        model: Optional model name override.

    Returns:
        Configured LLM provider instance.

    Raises:
        ValueError: If provider name is not recognized.
    """
    provider_name = (name or settings.llm_provider).lower()

    if provider_name not in PROVIDERS:
        available = ", ".join(PROVIDERS.keys())
        raise ValueError(f"Unknown provider '{provider_name}'. Available: {available}")

    provider_class = PROVIDERS[provider_name]
    logger.info(f"Creating {provider_name} provider")

    return provider_class(model=model)


def register_provider(name: str, provider_class: type[LLMProvider]) -> None:
    """
    Register a custom LLM provider.

    Args:
        name: Provider name for lookup.
        provider_class: Provider class implementing LLMProvider.
    """
    PROVIDERS[name.lower()] = provider_class
    logger.info(f"Registered custom provider: {name}")
