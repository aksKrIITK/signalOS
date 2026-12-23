from functools import lru_cache
from pathlib import Path
from typing import Dict, Optional

PROMPTS_DIR = Path(__file__).parent


@lru_cache(maxsize=64)
def _read_prompt_template(agent_name: str, version: str) -> Optional[str]:
    """Reads and caches a versioned prompt template file from disk."""
    prompt_path = PROMPTS_DIR / agent_name / f"{version}.txt"
    if not prompt_path.exists():
        return None
    return prompt_path.read_text(encoding="utf-8")


class PromptLoader:
    """Utility service for loading versioned prompt templates and injecting runtime variables."""

    @staticmethod
    def load_prompt(agent_name: str, version: str = "v1", variables: Optional[Dict[str, str]] = None) -> str:
        """
        Loads a versioned text prompt template from disk (cached in memory) for the specified agent persona.
        Substitutes double-curly-brace placeholder tags ({{variable}}) with provided variable mappings.
        """
        content = _read_prompt_template(agent_name, version)
        if content is None:
            # Fallback default prompt template
            content = f"Execute GTM task for {agent_name} with parameters: " + str(variables)

        if variables:
            for key, val in variables.items():
                content = content.replace(f"{{{{{key}}}}}", str(val))
        return content


prompt_loader = PromptLoader()
