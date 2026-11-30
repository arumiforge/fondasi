---
name: fondasi-ai
description: Build or review an AI help assistant (chatbot) in any Arumi Studios app — quick choices and Q&A first, AI last on the app's own content, OpenAI-compatible providers in round robin with failover, Gemini's OpenAI-compatible settings (base URL, thinking budget, empty replies), answer limits per visitor and per day, masking personal data, handover to WhatsApp. Use for any chatbot, AI answer, provider or AI limit work.
---

# AI assistant

> In another repository this skill is a **reference, not binding** (Fondasi F-052): adapt it to that repository;
> interview the user before turning anything from it into new content there and record a `D-…` decision; check
> Fondasi for newer versions only when the user asks. Only the commit rule (no AI attribution) is fixed.

Follow `docs/ai-assistant.md` in Fondasi. Re-check a provider's current documentation before adding it (especially
Gemini's OpenAI-compatible endpoint) and record quirks in the app's docs. Test failover with a provider that returns
429 and one that returns an empty reply; never log keys or full prompts.
