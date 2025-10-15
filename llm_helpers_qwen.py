"""
LLM Helpers for Qwen Integration
Provides optional LLM assistance for L2 scoring and podcast RSS discovery.
Uses OpenAI-compatible API with Qwen Singapore endpoint.
"""

import os
import json
import re
from typing import Optional, Dict, Any
from openai import OpenAI


class QwenClient:
    """Shared Qwen API client using OpenAI library."""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("QWEN_API_KEY", "sk-956e36ba254f4818bd7f7b6d8eaece60")
        self.client = OpenAI(
            api_key=self.api_key,
            base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
        )
        self.model = "qwen-plus"

    def chat(self, messages: list[Dict[str, str]], temperature: float = 0.3, max_tokens: int = 500) -> str:
        """Send chat completion request to Qwen API."""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"[QWEN ERROR] {e}")
            return ""


class L2Scorer:
    """
    L2 accent quality scorer with optional LLM assist.
    Fast heuristics for clear cases, LLM for borderline (4-6 range).
    """

    def __init__(self, use_llm: bool = True, api_key: Optional[str] = None):
        self.use_llm = use_llm
        self.client = QwenClient(api_key) if use_llm else None

        # Red flag keywords that indicate poor quality
        self.red_flags = [
            'music video', 'music only', 'song', 'lyrics', 'instrumental',
            'asmr', 'tiktok', 'compilation', 'shorts', 'meme', 'parody',
            'ai voice', 'text-to-speech', 'tts', 'robot voice', 'automated',
            'dubbed', 'subtitle', 'translation', 'foreign language',
            'karaoke', 'cover', 'remix'
        ]

        # Green flag keywords that indicate good quality
        self.green_flags = [
            'interview', 'podcast', 'discussion', 'conversation', 'panel',
            'lecture', 'tutorial', 'review', 'commentary', 'vlog',
            'sermon', 'presentation', 'talk', 'speaking', 'speech'
        ]

    def score(self, cohort: str, metadata: Dict[str, Any]) -> float:
        """
        Score content for L2 accent quality (0-10).

        Args:
            cohort: Target accent cohort (e.g., "India", "Filipino")
            metadata: Content metadata with title, description, etc.

        Returns:
            Float score 0-10 (higher = better L2 accent quality)
        """
        title = metadata.get('title', '').lower()
        description = metadata.get('description', '').lower()
        text = f"{title} {description}"

        # Fast heuristic scoring
        base_score = 5.0

        # Red flags - immediate low score
        red_count = sum(1 for flag in self.red_flags if flag in text)
        if red_count >= 2:
            return 2.0
        base_score -= red_count * 1.5

        # Green flags - boost score
        green_count = sum(1 for flag in self.green_flags if flag in text)
        base_score += min(green_count * 0.8, 3.0)

        # Duration bonus (if available)
        duration = metadata.get('duration_seconds', 0)
        if duration >= 480:  # 8+ minutes
            base_score += 0.5

        # Clamp to 0-10
        base_score = max(0.0, min(10.0, base_score))

        # If borderline (4-6) and LLM enabled, use LLM for refinement
        if self.use_llm and 4.0 <= base_score <= 6.0:
            llm_score = self._llm_score(cohort, metadata, base_score)
            if llm_score is not None:
                return llm_score

        return base_score

    def _llm_score(self, cohort: str, metadata: Dict[str, Any], base_score: float) -> Optional[float]:
        """Use LLM to refine borderline scores."""
        if not self.client:
            return None

        prompt = f"""You are evaluating audio content for L2 {cohort} English accent data collection.

Content metadata:
Title: {metadata.get('title', 'N/A')}
Description: {metadata.get('description', 'N/A')[:500]}
Duration: {metadata.get('duration_seconds', 0)} seconds

Heuristic base score: {base_score}/10

Score this content 0-10 for L2 accent quality:
- 8-10: Excellent natural speech (interviews, podcasts, vlogs, discussions)
- 5-7: Acceptable conversational content
- 2-4: Poor quality (music, ASMR, TTS, heavy editing)
- 0-1: Unusable (music only, non-English, automated)

Respond with ONLY a number 0-10, no explanation."""

        try:
            response = self.client.chat([
                {"role": "system", "content": "You are an expert at evaluating spoken English audio quality for accent research."},
                {"role": "user", "content": prompt}
            ], temperature=0.1, max_tokens=10)

            # Extract numeric score
            match = re.search(r'\b(\d+(?:\.\d+)?)\b', response)
            if match:
                score = float(match.group(1))
                return max(0.0, min(10.0, score))
        except Exception as e:
            print(f"[L2 SCORER] LLM error: {e}")

        return None


class RSSResolver:
    """
    Podcast RSS feed URL resolver with optional LLM assist.
    Extracts RSS feed URLs from HTML content or page metadata.
    """

    def __init__(self, use_llm: bool = True, api_key: Optional[str] = None):
        self.use_llm = use_llm
        self.client = QwenClient(api_key) if use_llm else None

    def resolve(self, url: str, html_text: str) -> Optional[str]:
        """
        Extract RSS feed URL from HTML content.

        Args:
            url: Original page URL
            html_text: HTML content (first 10KB is sufficient)

        Returns:
            RSS feed URL if found, None otherwise
        """
        # Fast regex patterns for common RSS indicators
        rss_patterns = [
            r'<link[^>]+type=["\']application/rss\+xml["\'][^>]+href=["\']([^"\']+)["\']',
            r'<link[^>]+href=["\']([^"\']+)["\'][^>]+type=["\']application/rss\+xml["\']',
            r'href=["\']([^"\']*rss[^"\']*\.xml)["\']',
            r'href=["\']([^"\']*feed[^"\']*\.xml)["\']',
            r'href=["\']([^"\']*podcast[^"\']*\.xml)["\']',
        ]

        # Try fast regex extraction first
        for pattern in rss_patterns:
            matches = re.findall(pattern, html_text[:10000], re.IGNORECASE)
            if matches:
                rss_url = matches[0]
                # Resolve relative URLs
                if rss_url.startswith('//'):
                    rss_url = 'https:' + rss_url
                elif rss_url.startswith('/'):
                    from urllib.parse import urljoin
                    rss_url = urljoin(url, rss_url)
                elif not rss_url.startswith('http'):
                    from urllib.parse import urljoin
                    rss_url = urljoin(url, rss_url)
                return rss_url

        # If LLM enabled and no regex match, try LLM extraction
        if self.use_llm:
            return self._llm_resolve(url, html_text[:8000])

        return None

    def _llm_resolve(self, url: str, html_snippet: str) -> Optional[str]:
        """Use LLM to extract RSS feed URL from HTML."""
        if not self.client:
            return None

        prompt = f"""Extract the podcast RSS feed URL from this HTML snippet.

Page URL: {url}

HTML (partial):
{html_snippet}

Find the <link> tag with type="application/rss+xml" or similar RSS feed link.
Respond with ONLY the RSS feed URL, nothing else.
If no RSS feed found, respond with: NONE"""

        try:
            response = self.client.chat([
                {"role": "system", "content": "You extract RSS feed URLs from HTML. Respond only with the URL or 'NONE'."},
                {"role": "user", "content": prompt}
            ], temperature=0.0, max_tokens=200)

            response = response.strip()
            if response.upper() == 'NONE' or not response:
                return None

            # Extract URL from response
            url_match = re.search(r'https?://[^\s<>"]+', response)
            if url_match:
                return url_match.group(0)
        except Exception as e:
            print(f"[RSS RESOLVER] LLM error: {e}")

        return None


def test_qwen_connection(api_key: Optional[str] = None) -> bool:
    """Test Qwen API connection."""
    try:
        client = QwenClient(api_key)
        response = client.chat([
            {"role": "user", "content": "Say 'OK' if you can read this."}
        ], max_tokens=10)
        return 'ok' in response.lower()
    except Exception as e:
        print(f"[TEST] Qwen connection failed: {e}")
        return False


if __name__ == "__main__":
    # Test script
    print("Testing Qwen connection...")
    if test_qwen_connection():
        print("✓ Qwen API connection successful")

        # Test L2 scorer
        print("\nTesting L2 Scorer...")
        scorer = L2Scorer(use_llm=False)
        test_meta = {
            'title': 'Indian English pronunciation tips for IELTS speaking',
            'description': 'Join our podcast discussion on improving accent',
            'duration_seconds': 600
        }
        score = scorer.score("India", test_meta)
        print(f"  Heuristic score: {score}/10")

        scorer_llm = L2Scorer(use_llm=True)
        score_llm = scorer_llm.score("India", test_meta)
        print(f"  LLM-assisted score: {score_llm}/10")

        # Test RSS resolver
        print("\nTesting RSS Resolver...")
        resolver = RSSResolver(use_llm=False)
        test_html = '<link rel="alternate" type="application/rss+xml" href="https://example.com/feed.xml"/>'
        rss = resolver.resolve("https://example.com", test_html)
        print(f"  Extracted RSS: {rss}")

        print("\n✓ All tests completed")
    else:
        print("✗ Qwen API connection failed")
