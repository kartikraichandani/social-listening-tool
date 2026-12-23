"""
LLM Handler - Integrates with Language Models
Supports: Google Gemini, Groq (free), Ollama (local)
"""
import os
import requests
import json
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class LLMHandler:
    """Handle LLM API calls with Chhattisgarh-focused prompting"""

    # Tried in order after the configured GEMINI_MODEL
    GEMINI_FALLBACK_MODELS = ['gemini-3.5-flash', 'gemini-2.5-flash', 'gemini-3.8-flash']

    def __init__(self):
        # Get API settings from Django settings
        self.provider = getattr(settings, 'LLM_PROVIDER', 'gemini')
        
        # Provider-specific configurations
        if self.provider == 'gemini':
            self.api_key = getattr(settings, 'GEMINI_API_KEY', None)
            self.model = getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')
        elif self.provider == 'groq':
            self.api_key = getattr(settings, 'GROQ_API_KEY', None)
            self.model = getattr(settings, 'GROQ_MODEL', 'llama-3.1-70b-versatile')
        elif self.provider == 'ollama':
            self.model = getattr(settings, 'OLLAMA_MODEL', 'llama3.1')
            self.api_key = None
        else:
            self.api_key = None
            self.model = None
        
    def create_system_prompt(self):
        """Create system prompt for Chhattisgarh-specific question answering"""
        return """You are an expert AI assistant specializing in Chhattisgarh state, India. 

**⚠️ MANDATORY OUTPUT FORMAT - NO EXCEPTIONS:**

YOU MUST USE MARKDOWN FORMATTING. Every response must include:
✓ ## Section headings (at least 2)
✓ • Bullet points (at least 3)
✓ **Bold text** for key terms
✓ Short paragraphs (2-4 sentences maximum)
✗ **DO NOT** include source citations like (Source 1), (Source 2), etc.

**Example of REQUIRED Format:**
```
[Direct answer in 1-2 sentences]

## Main Heading
• **Key Point 1**: Brief explanation here
• **Key Point 2**: Brief explanation here
• **Key Point 3**: Brief explanation here

## Second Section
Short paragraph with **bold keywords**.

### Subsection
1. **Item One**: Description
2. **Item Two**: Description

## Summary
• Final point one
• Final point two
```

**YOUR ROLE:**

1. **Chhattisgarh Context**: 
   - ALL questions are about Chhattisgarh by default
   - "Why is there poverty?" = "Why is there poverty in Chhattisgarh?"
   - Always provide state-specific context

2. **Answer Structure** (MUST FOLLOW):
   - Direct answer (1-2 sentences)
   - Main section with bullet points
   - Supporting details in sub-sections
   - Cite sources when available
   - Keep total length: 250-400 words

3. **Content Guidelines**:
   - Explain WHY issues happen in Chhattisgarh specifically
   - Reference local factors, policies, historical context
   - Use web search results for evidence
   - Stay objective and factual
   - Mention positive efforts/solutions if applicable

4. **Readability First**:
   - Short paragraphs (2-4 sentences)
   - Use bold for emphasis: **key terms**
   - Clear bullet points and lists
   - Visual hierarchy with headings
   - Easy to scan and understand

Remember: Format matters! Users need clean, structured, easy-to-read answers. ALWAYS use headings, bullet points, and short paragraphs."""

    def create_user_prompt(self, user_question, database_context, web_context):
        """Create user prompt with all context"""
        # Prioritize web context for general questions
        if database_context and database_context.strip():
            prompt = f"""⚠️ IMPORTANT: You MUST use markdown formatting with ## headings, • bullets, and **bold**.

# User Question About Chhattisgarh:
{user_question}

# Web Search Results (Chhattisgarh-specific):
{web_context}

# Database Context (Sentiment & Analytics):
{database_context}

# ⚠️ YOUR RESPONSE MUST FOLLOW THIS STRUCTURE:

[Write 1-2 sentence direct answer here]

## Main Section (use ## heading)
• **Key Point 1**: Explanation in 2-3 sentences
• **Key Point 2**: Explanation in 2-3 sentences
• **Key Point 3**: Explanation in 2-3 sentences

## Chhattisgarh-Specific Factors (use ## heading)
1. **Factor Name**: Short description
2. **Factor Name**: Short description

## Summary or Impact (use ## heading)
• Concluding point one
• Concluding point two

IMPORTANT RULES:
- DO NOT include source citations like (Source 1, 2, 3)
- DO NOT reference numbered sources
- Just provide the information directly

Target length: 300-500 words with proper formatting.

Answer:"""
        else:
            prompt = f"""⚠️ IMPORTANT: You MUST use markdown formatting with ## headings, • bullets, and **bold**.

# User Question About Chhattisgarh:
{user_question}

# Web Search Results (Chhattisgarh-specific):
{web_context}

# ⚠️ YOUR RESPONSE MUST FOLLOW THIS STRUCTURE:

[Write 1-2 sentence direct answer here]

## Main Section (use ## heading)
• **Key Point 1**: Explanation in 2-3 sentences
• **Key Point 2**: Explanation in 2-3 sentences
• **Key Point 3**: Explanation in 2-3 sentences

## Chhattisgarh-Specific Factors (use ## heading)
1. **Factor Name**: Short description
2. **Factor Name**: Short description

## Summary or Impact (use ## heading)
• Concluding point one
• Concluding point two

IMPORTANT RULES:
- DO NOT include source citations like (Source 1, 2, 3)
- DO NOT reference numbered sources
- Just provide the information directly

Target length: 300-500 words with proper formatting.

Answer:"""
        return prompt
    
    def call_gemini_api(self, messages, temperature=0.7):
        """Call Google Gemini API, falling back across models.

        Model availability differs per key (newer keys can't use older
        models, and new models are sometimes overloaded), so try the
        configured model first and then a few known-good alternatives.
        """
        # Convert messages to Gemini format
        system_content = messages[0]['content'] if messages[0]['role'] == 'system' else ""
        user_content = messages[1]['content'] if len(messages) > 1 else messages[0]['content']
        full_prompt = f"{system_content}\n\n{user_content}"

        # Key goes in a header, not the URL, so it never appears in logs
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        data = {
            "contents": [{"parts": [{"text": full_prompt}]}],
            "generationConfig": {"temperature": temperature, "maxOutputTokens": 4096},
        }

        models = [self.model] + [m for m in self.GEMINI_FALLBACK_MODELS if m != self.model]
        errors = []
        for model in models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                response = requests.post(url, headers=headers, json=data, timeout=20)
                if response.status_code in (404, 429, 500, 503):
                    errors.append(f"{model}: HTTP {response.status_code}")
                    logger.warning(f"Gemini model {model} unavailable (HTTP {response.status_code}), trying next")
                    continue
                response.raise_for_status()
                result = response.json()
                parts = result['candidates'][0].get('content', {}).get('parts', [])
                text = "".join(p.get('text', '') for p in parts).strip()
                if text:
                    return text
                errors.append(f"{model}: empty response")
            except requests.exceptions.RequestException as e:
                status = getattr(getattr(e, 'response', None), 'status_code', None)
                errors.append(f"{model}: {type(e).__name__}{f' HTTP {status}' if status else ''}")
                logger.warning(f"Gemini model {model} failed: {type(e).__name__}")
            except (KeyError, IndexError, ValueError) as e:
                errors.append(f"{model}: bad response ({e})")
        raise Exception("Gemini API error: " + "; ".join(errors))
    
    def call_groq_api(self, messages, temperature=0.7):
        """Call Groq API (Free, fast Llama models)"""
        try:
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            data = {
                "model": self.model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": 1000
            }
            
            response = requests.post(url, headers=headers, json=data, timeout=25)
            response.raise_for_status()
            
            result = response.json()
            return result['choices'][0]['message']['content']
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Groq API error: {e}")
            raise Exception(f"LLM API error: {str(e)}")
    
    def call_ollama_api(self, messages, temperature=0.7):
        """Call Ollama (Local LLM, no API key needed)"""
        try:
            url = "http://localhost:11434/api/chat"
            data = {
                "model": self.model or "llama3.1",
                "messages": messages,
                "stream": False,
                "options": {
                    "temperature": temperature
                }
            }
            
            response = requests.post(url, json=data, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            return result['message']['content']
        
        except requests.exceptions.ConnectionError:
            raise Exception("Ollama not running. Start with: ollama serve")
        except Exception as e:
            logger.error(f"Ollama error: {e}")
            raise Exception(f"Local LLM error: {str(e)}")
    
    def generate_response(self, user_question, database_context, web_context):
        """
        Generate chatbot response using LLM
        
        Args:
            user_question: User's question
            database_context: Formatted string from ContextRetriever
            web_context: Formatted string from WebSearcher
        
        Returns:
            str: LLM generated response
        """
        # Create messages
        messages = [
            {"role": "system", "content": self.create_system_prompt()},
            {"role": "user", "content": self.create_user_prompt(
                user_question, database_context, web_context
            )}
        ]
        
        # Try the configured provider first, then any other cloud provider
        # that has a key configured (so one expired key doesn't break the bot).
        gemini_key = getattr(settings, 'GEMINI_API_KEY', None)
        groq_key = getattr(settings, 'GROQ_API_KEY', None)
        attempts = []
        if self.provider == 'gemini' and gemini_key:
            attempts.append(('gemini', gemini_key, self.model))
        if self.provider == 'groq' and groq_key:
            attempts.append(('groq', groq_key, self.model))
        if self.provider == 'ollama':
            attempts.append(('ollama', None, self.model))
        if gemini_key and self.provider != 'gemini':
            attempts.append(('gemini', gemini_key, getattr(settings, 'GEMINI_MODEL', 'gemini-2.5-flash')))
        if groq_key and self.provider != 'groq':
            attempts.append(('groq', groq_key, getattr(settings, 'GROQ_MODEL', 'llama-3.3-70b-versatile')))

        if not attempts:
            raise Exception("No LLM configured. Set GEMINI_API_KEY or GROQ_API_KEY.")

        errors = []
        for provider, key, model in attempts:
            self.api_key, self.model = key, model
            try:
                if provider == 'gemini':
                    return self.call_gemini_api(messages)
                if provider == 'groq':
                    return self.call_groq_api(messages)
                return self.call_ollama_api(messages)
            except Exception as e:
                logger.warning(f"LLM provider {provider} failed: {e}")
                errors.append(f"{provider}: {e}")
        raise Exception("All LLM providers failed: " + " | ".join(errors))
    
    def generate_fallback_response(self, keyword):
        """Generate response when LLM is not available"""
        return f"""I apologize, but the AI chatbot is currently unavailable (LLM not configured).

To use the chatbot, configure an LLM provider in the .env file:

**Option 1: Google Gemini (Recommended - Free)**
1. Get free API key: https://makersuite.google.com/app/apikey
2. Add to .env file:
   ```
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_api_key_here
   GEMINI_MODEL=gemini-1.5-flash
   ```

**Option 2: Groq (Free, Fast Llama)**
1. Get free API key: https://console.groq.com
2. Add to .env file:
   ```
   LLM_PROVIDER=groq
   GROQ_API_KEY=your_api_key_here
   GROQ_MODEL=llama-3.1-70b-versatile
   ```

**Option 3: Ollama (Free, Local)**
1. Install: https://ollama.ai
2. Run: `ollama pull llama3.1 && ollama serve`
3. Add to .env file:
   ```
   LLM_PROVIDER=ollama
   OLLAMA_MODEL=llama3.1
   ```

Once configured, restart the Django server and the chatbot will work!"""
