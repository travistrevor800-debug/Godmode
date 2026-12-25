"""Godmode provider gateway. User-supplied keys are request-scoped and never persisted."""
from __future__ import annotations
import os
from typing import Any
import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

app = FastAPI(title="Godmode API", version="2.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Content-Type", "X-Provider-API-Key"], allow_credentials=False)

PROVIDER_ENV = {"deepseek": "DEEPSEEK_API_KEY", "google": "GEMINI_API_KEY"}

PROVIDERS: dict[str, dict[str, str]] = {
 "openai": {"base":"https://api.openai.com/v1", "kind":"openai"},
 "deepseek": {"base":"https://api.deepseek.com/v1", "kind":"openai"},
 "xai": {"base":"https://api.x.ai/v1", "kind":"openai"},
 "mistral": {"base":"https://api.mistral.ai/v1", "kind":"openai"},
 "groq": {"base":"https://api.groq.com/openai/v1", "kind":"openai"},
 "perplexity": {"base":"https://api.perplexity.ai", "kind":"openai"},
 "cohere": {"base":"https://api.cohere.com/compatibility/v1", "kind":"openai"},
 "together": {"base":"https://api.together.xyz/v1", "kind":"openai"},
 "fireworks": {"base":"https://api.fireworks.ai/inference/v1", "kind":"openai"},
 "anthropic": {"base":"https://api.anthropic.com/v1", "kind":"anthropic"},
 "google": {"base":"https://generativelanguage.googleapis.com/v1beta", "kind":"google"},
 "custom": {"base":"", "kind":"openai"},
}
class ChatRequest(BaseModel):
 provider: str
 model: str = Field(min_length=1, max_length=200)
 messages: list[dict[str, Any]] = Field(min_length=1, max_length=100)
 base_url: str | None = None
 temperature: float = Field(default=0.7, ge=0, le=2)
 max_tokens: int = Field(default=2048, ge=1, le=8192)

@app.get("/health")
def health(): return {"status":"ok", "service":"godmode-api", "version":"2.0.0"}
@app.get("/v1/providers")
def providers():
 return {"providers": sorted(PROVIDERS.keys()), "server_configured": [name for name, env_name in PROVIDER_ENV.items() if os.getenv(env_name)]}

@app.post("/v1/chat/completions")
async def chat(body: ChatRequest, x_provider_api_key: str | None = Header(default=None)):
 if not x_provider_api_key or len(x_provider_api_key) < 8:
  raise HTTPException(401, "A valid provider API key is required in X-Provider-API-Key.")
 provider = body.provider.lower()
 if provider not in PROVIDERS: raise HTTPException(400, "Unsupported provider. Choose a provider from /v1/providers.")
 spec = PROVIDERS[provider]
 base = (body.base_url or spec["base"]).rstrip("/")
 if provider == "custom" and not body.base_url: raise HTTPException(400, "Custom provider requires a base_url.")
 # Only allow HTTPS provider endpoints; prevents accidental credential forwarding to plain HTTP.
 if not base.startswith("https://"): raise HTTPException(400, "Provider endpoint must use HTTPS.")
 timeout = httpx.Timeout(90.0, connect=15.0)
 async with httpx.AsyncClient(timeout=timeout) as client:
  try:
   if spec["kind"] == "anthropic":
    system = "\n".join(str(m.get("content", "")) for m in body.messages if m.get("role") == "system")
    msgs = [{"role": m.get("role"), "content": m.get("content", "")} for m in body.messages if m.get("role") != "system"]
    payload = {"model":body.model,"max_tokens":body.max_tokens,"messages":msgs,"temperature":body.temperature}
    if system: payload["system"] = system
    response = await client.post(base+"/messages", headers={"x-api-key":x_provider_api_key,"anthropic-version":"2023-06-01","content-type":"application/json"}, json=payload)
    data = response.json()
    if response.is_error: raise HTTPException(response.status_code, _provider_error(data))
    answer = "\n".join(part.get("text", "") for part in data.get("content", []) if part.get("type") == "text")
   elif spec["kind"] == "google":
    contents=[]; system=[]
    for m in body.messages:
     role=m.get("role", "user"); content=str(m.get("content", ""))
     if role == "system": system.append(content)
     else: contents.append({"role":"model" if role == "assistant" else "user", "parts":[{"text":content}]})
    payload={"contents":contents,"generationConfig":{"temperature":body.temperature,"maxOutputTokens":body.max_tokens}}
    if system: payload["systemInstruction"]={"parts":[{"text":"\n".join(system)}]}
    response=await client.post(f"{base}/models/{body.model}:generateContent",params={"key":x_provider_api_key},json=payload)
    data=response.json()
    if response.is_error: raise HTTPException(response.status_code,_provider_error(data))
    answer="\n".join(p.get("text","") for p in data.get("candidates",[{}])[0].get("content",{}).get("parts",[]))
   else:
    response=await client.post(base+"/chat/completions",headers={"Authorization":f"Bearer {x_provider_api_key}"},json={"model":body.model,"messages":body.messages,"temperature":body.temperature,"max_tokens":body.max_tokens})
    data=response.json()
    if response.is_error: raise HTTPException(response.status_code,_provider_error(data))
    answer=data.get("choices",[{}])[0].get("message",{}).get("content", "")
   return {"choices":[{"message":{"role":"assistant","content":answer}}],"provider":provider,"model":body.model}
  except httpx.TimeoutException: raise HTTPException(504,"The AI provider timed out. Try again.")
  except httpx.RequestError: raise HTTPException(502,"Could not reach the AI provider. Check its status and endpoint.")

def _provider_error(data: Any) -> str:
 if isinstance(data, dict):
  error=data.get("error", data)
  if isinstance(error, dict): return str(error.get("message") or error.get("status") or "Provider rejected the request")[:500]
 return "Provider rejected the request"
