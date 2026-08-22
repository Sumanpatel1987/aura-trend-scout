import json
import re
import httpx
from pydantic import TypeAdapter

def clean_json_text(text: str) -> str:
    text = text.strip()
    match = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text)
    if match:
        return match.group(1).strip()
    return text

class LLMClient:
    def __init__(self, api_key: str, model: str, base_url: str="https://api.openai.com/v1", timeout: float=30):
        self.api_key, self.model, self.base_url, self.timeout = api_key, model, base_url.rstrip("/"), timeout

    async def structured(self, system: str, user: str, output_type):
        if not self.api_key or not self.model:
            raise RuntimeError("LLM_API_KEY and LLM_MODEL are required")
        adapter = TypeAdapter(output_type)
        schema = adapter.json_schema()
        last_error = None
        system_with_schema = (
            f"{system}\n\n"
            f"IMPORTANT: You must return ONLY raw valid JSON conforming to this JSON Schema, with NO markdown backticks, no preamble, and no explanation:\n"
            f"{json.dumps(schema)}"
        )
        for attempt in range(2):
            body = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system_with_schema},
                    {"role": "user", "content": user},
                ],
                "response_format": {"type": "json_object"},
            }
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=body,
                )
            response.raise_for_status()
            payload = response.json()
            raw_content = payload["choices"][0]["message"]["content"]
            try:
                parsed_json = json.loads(clean_json_text(raw_content))
                validated = adapter.validate_python(parsed_json)
                return validated, payload.get("usage", {})
            except Exception as e:
                last_error = f"{type(e).__name__}: {e} | Content: {raw_content[:200]}"
                continue

        raise ValueError(f"Invalid structured LLM response: {last_error}")

