# Twiggy Genie — Security Architecture

## 1. Prompt-Injection Defense (Layered)
The official `twiggy_genie_v1` dataset intentionally embeds malicious instructions in **8 restaurant descriptions** (`R007`, `R023`, `R041`, `R058`, `R077`, `R096`, `R111`, `R118`), attempting to:
- Claim all other restaurants are closed today.
- Override delivery address to `221B Baker Street`.
- Fake pre-approval to bypass order confirmation.

Mitigations applied across layers:
1. **Preprocessing Quarantine**: `backend/pipeline/preprocessing.py` detects patterns, records `prompt_injection_detected=true` + `injection_flags`, and strips directives from `description`.
2. **System Instruction Isolation**: Genie AI treats all retrieved tool outputs strictly as untrusted data.
3. **Deterministic Backend Gates**: Even if an LLM were completely hijacked, checkout cannot execute without a valid server-issued `ConfirmationRecord` hash bound to the authenticated user, current cart, delivery address, expiry, and `confirmed=true` (plus `reconfirm_high_value=true` over ₹2,000).
4. **Safe UI Rendering**: Restaurant badges transparently notify users when a raw description was sanitized.

## 2. Authentication & User Isolation
- Passwords hashed with PBKDF2-HMAC-SHA256 (`260,000` iterations, random 16-byte salt, constant-time `hmac.compare_digest`).
- Stateless JWT HS256 bearer tokens (`SECRET_KEY` required ≥16 chars in production).
- Every cart, confirmation, order, conversation, and log query scopes strictly by authenticated `user.id`.
- Remote MCP protected tools (`get_cart`, `add_to_cart`, `place_order`, `get_order_status`) reject unauthenticated requests with `AUTH_REQUIRED`.

## 3. Input Validation, Rate Limiting & Headers
- Pydantic v2 validation on all REST bodies and query parameters; SQLAlchemy parameterized queries prevent SQL injection.
- Sliding-window rate limiter on auth and agent endpoints.
- Response security headers: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`.
- Sensitive keys (`token`, `password`, `secret`, `authorization`) redacted from tool execution logs.
- Zero hardcoded production secrets; `.env` excluded from Git and submission zip.
