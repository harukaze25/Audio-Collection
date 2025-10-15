"""
Smart Query Generator for V6 Audio Collection Pipeline
Generates search queries for 77 locales with LLM assistance
"""

import json
import os
from typing import Dict, List, Optional
from pathlib import Path
from locale_config import LOCALE_REGISTRY, LocaleConfig

# Import OpenAI client for Qwen API
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("[WARNING] openai not installed. Install with: pip install openai")


class QueryGenerator:
    """Generates search queries for audio discovery."""

    def __init__(self, use_llm: bool = True):
        self.use_llm = use_llm and OPENAI_AVAILABLE
        self.registry = LOCALE_REGISTRY

        # Qwen API setup (Singapore endpoint)
        if self.use_llm:
            self.client = OpenAI(
                api_key=os.getenv("QWEN_API_KEY", "sk-956e36ba254f4818bd7f7b6d8eaece60"),
                base_url="https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
            )

    def generate_all_queries(self, output_file: str = "query_seeds_v7.json") -> Dict:
        """Generate queries for all locales."""
        print("=" * 80)
        print("GENERATING QUERIES FOR 77 LOCALES")
        print("=" * 80)

        all_queries = {}

        # Tier 1: Accented English
        tier1_locales = self.registry.get_tier1_locales()
        print(f"\n📝 Generating Tier 1 queries ({len(tier1_locales)} locales)...")

        for i, locale in enumerate(tier1_locales, 1):
            print(f"  [{i}/{len(tier1_locales)}] {locale.display_name}...", end=" ")
            queries = self._generate_locale_queries(locale)
            all_queries[locale.locale_id] = queries
            print(f"✓ {sum(len(q) for q in queries.values())} queries")

        # Tier 2: Native Languages
        tier2_locales = self.registry.get_tier2_locales()
        print(f"\n📝 Generating Tier 2 queries ({len(tier2_locales)} locales)...")

        for i, locale in enumerate(tier2_locales, 1):
            print(f"  [{i}/{len(tier2_locales)}] {locale.display_name}...", end=" ")
            queries = self._generate_locale_queries(locale)
            all_queries[locale.locale_id] = queries
            print(f"✓ {sum(len(q) for q in queries.values())} queries")

        # Save to file
        output_path = Path(__file__).parent / output_file
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(all_queries, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Queries saved to: {output_path}")
        print(f"📊 Total locales: {len(all_queries)}")

        total_queries = sum(sum(len(q) for q in queries.values()) for queries in all_queries.values())
        print(f"📊 Total queries: {total_queries}")

        return all_queries

    def _generate_locale_queries(self, locale: LocaleConfig) -> Dict[str, List[str]]:
        """Generate queries for a single locale."""

        if self.use_llm:
            return self._generate_with_llm(locale)
        else:
            return self._generate_deterministic(locale)

    def _generate_deterministic(self, locale: LocaleConfig) -> Dict[str, List[str]]:
        """Generate queries using deterministic templates (no LLM)."""

        queries = {
            "youtube": [],
            "archive": [],
            "podcast": []
        }

        # Base patterns
        content_types = ["podcast", "interview", "conversation", "talk show", "radio"]
        topics = ["culture", "news", "lifestyle", "technology", "education"]

        if locale.tier == 1:  # Accented English
            # YouTube queries
            for term in locale.search_terms[:3]:
                for content in content_types[:3]:
                    queries["youtube"].append(f"{term} {content}")
                    queries["youtube"].append(f"{locale.search_language} {term} {content}")

            # Add topic-specific queries
            for topic in topics:
                queries["youtube"].append(f"{locale.search_terms[0]} {topic} podcast")

            # Archive.org queries
            for term in locale.search_terms[:2]:
                queries["archive"].append(f"{term} audio")
                queries["archive"].append(f"{locale.search_language} {term}")

            # Podcast queries
            for term in locale.search_terms[:3]:
                queries["podcast"].append(f"{term} podcast")

        else:  # Native language (Tier 2)
            # YouTube queries (native language)
            native_content = ["podcast", "interview", "radio", "talk", "conversation"]
            for term in locale.search_terms[:2]:
                for content in native_content:
                    queries["youtube"].append(f"{term} {content}")

            # Add specific queries in native script if available
            for term in locale.search_terms:
                queries["youtube"].append(f"{term}")

            # Archive.org queries
            for term in locale.search_terms[:2]:
                queries["archive"].append(f"{locale.display_name} audio")
                queries["archive"].append(f"{term} radio")

            # Podcast queries
            queries["podcast"].append(f"{locale.display_name} podcast")
            for term in locale.search_terms[:2]:
                queries["podcast"].append(f"{term} podcast")

        return queries

    def _generate_with_llm(self, locale: LocaleConfig) -> Dict[str, List[str]]:
        """Generate queries using LLM for better locale-specific results."""

        prompt = self._build_llm_prompt(locale)

        try:
            response = self.client.chat.completions.create(
                model="qwen-plus",
                messages=[
                    {
                        "role": "system",
                        "content": "You are an expert in generating search queries for audio content discovery across different languages and cultures."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7
            )

            content = response.choices[0].message.content
            queries = self._parse_llm_response(content)

            # Validate we got reasonable output
            if queries and all(len(q) > 5 for q in queries.values()):
                return queries
            else:
                print(f"[LLM WARNING] Incomplete response for {locale.locale_id}, using fallback")
                return self._generate_deterministic(locale)

        except Exception as e:
            print(f"[LLM ERROR] {e}, using deterministic fallback")
            return self._generate_deterministic(locale)

    def _build_llm_prompt(self, locale: LocaleConfig) -> str:
        """Build LLM prompt for query generation."""

        if locale.tier == 1:  # Accented English
            return f"""Generate search queries to find accented English audio content from {locale.display_name}.

Locale: {locale.display_name}
Region: {locale.region}
Target: Conversational English spoken by people from this locale (not native English speakers)

Requirements:
1. Generate 20 YouTube queries
2. Generate 10 Archive.org queries
3. Generate 8 Podcast queries

Focus on:
- Conversational content (podcasts, interviews, vlogs)
- Educational content (language learning, tutorials)
- Cultural content (storytelling, discussions)
- Avoid: Music, ASMR, audiobooks, scripted content

Use these locale-specific terms when relevant: {', '.join(locale.search_terms[:5])}

Return ONLY a JSON object in this format:
{{
  "youtube": ["query1", "query2", ...],
  "archive": ["query1", "query2", ...],
  "podcast": ["query1", "query2", ...]
}}"""

        else:  # Native language (Tier 2)
            return f"""Generate search queries to find native {locale.display_name} audio content.

Language: {locale.display_name}
Language Code: {locale.language_code}
Region: {locale.region}
Target: Native speakers having natural conversations

Requirements:
1. Generate 20 YouTube queries
2. Generate 10 Archive.org queries
3. Generate 8 Podcast queries

Focus on:
- Conversational podcasts and interviews
- Radio shows and talk shows
- Cultural discussions and storytelling
- Educational content in native language
- Avoid: Music, ASMR, audiobooks, formal lectures

Use these language-specific terms: {', '.join(locale.search_terms[:5])}

Important:
- Mix English queries with native script queries when applicable
- Use common romanizations when relevant
- Focus on conversational, natural speech

Return ONLY a JSON object in this format:
{{
  "youtube": ["query1", "query2", ...],
  "archive": ["query1", "query2", ...],
  "podcast": ["query1", "query2", ...]
}}"""

    def _parse_llm_response(self, content: str) -> Optional[Dict[str, List[str]]]:
        """Parse LLM JSON response with fallback strategies."""

        import re

        # Strategy 1: Try markdown code block
        json_match = re.search(r'```json\s*(.*?)\s*```', content, re.DOTALL | re.IGNORECASE)
        if json_match:
            try:
                return json.loads(json_match.group(1))
            except json.JSONDecodeError:
                pass

        # Strategy 2: Try any code block
        code_blocks = re.findall(r'```(.*?)```', content, re.DOTALL)
        for block in code_blocks:
            try:
                parsed = json.loads(block.strip())
                if isinstance(parsed, dict) and 'youtube' in parsed:
                    return parsed
            except json.JSONDecodeError:
                continue

        # Strategy 3: Find JSON object pattern
        obj_match = re.search(r'\{[\s\S]*"youtube"[\s\S]*\}', content, re.DOTALL)
        if obj_match:
            try:
                return json.loads(obj_match.group(0))
            except json.JSONDecodeError:
                pass

        # Strategy 4: Parse entire content
        try:
            parsed = json.loads(content)
            if isinstance(parsed, dict) and 'youtube' in parsed:
                return parsed
        except json.JSONDecodeError:
            pass

        return None


def main():
    """Main execution."""
    import argparse

    parser = argparse.ArgumentParser(description="Generate search queries for V6 audio collection")
    parser.add_argument("--no-llm", action="store_true", help="Disable LLM, use deterministic generation")
    parser.add_argument("--output", default="query_seeds_v7.json", help="Output file name")
    parser.add_argument("--test", action="store_true", help="Test with 3 sample locales only")

    args = parser.parse_args()

    generator = QueryGenerator(use_llm=not args.no_llm)

    if args.test:
        # Test with 3 locales only
        print("🧪 TEST MODE - Generating for 3 sample locales")
        test_queries = {}

        test_locales = [
            generator.registry.get_locale("IN_EN"),
            generator.registry.get_locale("JP_EN"),
            generator.registry.get_locale("HI_NATIVE")
        ]

        for locale in test_locales:
            if locale:
                print(f"\n📝 {locale.display_name}...")
                queries = generator._generate_locale_queries(locale)
                test_queries[locale.locale_id] = queries

                print(f"  YouTube: {len(queries['youtube'])} queries")
                print(f"  Archive: {len(queries['archive'])} queries")
                print(f"  Podcast: {len(queries['podcast'])} queries")
                print(f"  Sample: {queries['youtube'][0]}")

        # Save test output
        test_output = Path(__file__).parent / "query_seeds_test.json"
        with open(test_output, 'w', encoding='utf-8') as f:
            json.dump(test_queries, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Test queries saved to: {test_output}")

    else:
        # Full generation
        generator.generate_all_queries(output_file=args.output)


if __name__ == "__main__":
    main()
