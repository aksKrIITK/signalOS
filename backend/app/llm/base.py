from abc import ABC, abstractmethod
from typing import Any, AsyncGenerator, Dict, List, Optional, Type, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T", bound=BaseModel)


class ChatMessage(BaseModel):
    """
    Standard message unit exchanged in multi-turn LLM dialogs.

    Attributes:
        role (str): Message sender identity ('system', 'user', 'assistant', 'tool').
        content (str): Plain text or formatted message body.
        name (Optional[str]): Optional participant or function name identifier.
        tool_calls (Optional[List[Dict[str, Any]]]): Function/tool call requests from the model.
    """
    role: str = Field(description="'system', 'user', 'assistant', 'tool'")
    content: str
    name: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None


class TokenUsage(BaseModel):
    """
    Token metrics and calculated cost breakdown for an LLM interaction.

    Attributes:
        input_tokens (int): Number of prompt tokens processed.
        output_tokens (int): Number of completion tokens generated.
        total_tokens (int): Sum of prompt and completion tokens.
        cost_usd (float): Computed operational cost in USD based on model pricing.
    """
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0


class LLMResponse(BaseModel):
    """
    Standard normalized response wrapper returned by all LLM provider backends.

    Attributes:
        content (str): Generated completion text.
        tool_calls (Optional[List[Dict[str, Any]]]): Invocations requested by model.
        usage (TokenUsage): Accrued token usage and cost.
        model (str): Name of model providing the inference.
        provider (str): Provider backend identifier ('openai', 'anthropic', 'gemini', 'mock').
        latency_ms (int): Round-trip API latency in milliseconds.
    """
    content: str
    tool_calls: Optional[List[Dict[str, Any]]] = None
    usage: TokenUsage = Field(default_factory=TokenUsage)
    model: str
    provider: str
    latency_ms: int = 0


class LLMProvider(ABC):
    """Abstract base class defining uniform LLM provider interface across model backends."""

    @abstractmethod
    async def generate(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 2000,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_choice: Optional[str] = None,
    ) -> LLMResponse:
        """
        Executes an asynchronous chat completion request.

        Args:
            messages (List[ChatMessage]): Sequence of conversational messages.
            model (Optional[str]): Override target model name.
            temperature (float): Sampling temperature. Defaults to 0.2.
            max_tokens (int): Maximum output tokens. Defaults to 2000.
            tools (Optional[List[Dict[str, Any]]]): Schema definitions of callable tools.
            tool_choice (Optional[str]): Enforcement directive for tool invocation.

        Returns:
            LLMResponse: Normalized response with content, tool calls, and usage metrics.
        """
        pass

    @abstractmethod
    async def generate_structured(
        self,
        messages: List[ChatMessage],
        response_schema: Type[T],
        model: Optional[str] = None,
        temperature: float = 0.1,
    ) -> T:
        """
        Generates a validated structured output adhering to a Pydantic schema.

        Args:
            messages (List[ChatMessage]): Input messages sequence.
            response_schema (Type[T]): Target Pydantic model class.
            model (Optional[str]): Override target model name.
            temperature (float): Sampling temperature. Defaults to 0.1.

        Returns:
            T: Instantiated and validated Pydantic model instance.
        """
        pass

    @abstractmethod
    async def stream(
        self,
        messages: List[ChatMessage],
        model: Optional[str] = None,
        temperature: float = 0.2,
    ) -> AsyncGenerator[str, None]:
        """
        Asynchronously streams completion chunks as they are generated.

        Args:
            messages (List[ChatMessage]): Input conversation messages.
            model (Optional[str]): Override target model name.
            temperature (float): Sampling temperature. Defaults to 0.2.

        Yields:
            str: Partial text tokens received from provider stream.
        """
        pass
