"""
Locale Configuration for V6 Audio Collection Pipeline
Supports 77 locales across 2 tiers:
- Tier 1: 51 Accented English locales
- Tier 2: 26 Native language locales
"""

from typing import Dict, List, Optional
from dataclasses import dataclass


@dataclass
class LocaleConfig:
    """Configuration for a single locale."""
    locale_id: str              # e.g., "India_EN", "Hindi_HI"
    tier: int                   # 1 (Accented English) or 2 (Native)
    display_name: str           # e.g., "India (English)", "Hindi"
    language_code: str          # ISO 639 code: EN, HI, etc.
    search_language: str        # Language to use for queries
    target_hours: int           # Target collection hours

    # Quality filters
    use_l2_scoring: bool        # True for accented English, False for native
    min_quality_score: float    # 0-10 scale

    # Search hints
    search_terms: List[str]     # Additional search keywords
    platforms: List[str]        # Preferred platforms

    # Optional metadata
    region: Optional[str] = None
    notes: Optional[str] = None


class LocaleRegistry:
    """Registry of all supported locales."""

    def __init__(self):
        self.locales: Dict[str, LocaleConfig] = {}
        self._initialize_tier1_accented_english()
        self._initialize_tier2_native_languages()

    def _initialize_tier1_accented_english(self):
        """Initialize 51 Accented English locales."""

        # Native English speakers (for baseline comparison)
        native_english = [
            ("US_EN", "United States (English)", "North America"),
            ("UK_EN", "United Kingdom (English)", "Europe"),
            ("AU_EN", "Australia (English)", "Oceania"),
            ("CA_EN", "Canada (English)", "North America"),
            ("NZ_EN", "New Zealand (English)", "Oceania"),
            ("IE_EN", "Ireland (English)", "Europe"),
        ]

        for locale_id, name, region in native_english:
            self.locales[locale_id] = LocaleConfig(
                locale_id=locale_id,
                tier=1,
                display_name=name,
                language_code="EN",
                search_language="English",
                target_hours=100,  # Baseline collection
                use_l2_scoring=False,  # Native speakers
                min_quality_score=6.0,
                search_terms=["podcast", "interview", "talk show", "conversation"],
                platforms=["youtube", "archive", "podcast"],
                region=region,
                notes="Native English baseline"
            )

        # Asian L2 English
        asian_l2 = [
            ("IN_EN", "India (English)", "South Asia", ["hinglish", "indian accent", "desi"]),
            ("SG_EN", "Singapore (English)", "Southeast Asia", ["singlish", "singaporean"]),
            ("MY_EN", "Malaysia (English)", "Southeast Asia", ["manglish", "malaysian"]),
            ("PH_EN", "Philippines (English)", "Southeast Asia", ["taglish", "filipino accent"]),
            ("HK_EN", "Hong Kong (English)", "East Asia", ["hong kong accent", "cantonese english"]),
            ("JP_EN", "Japan (English)", "East Asia", ["japanese accent", "japanese english"]),
            ("KR_EN", "South Korea (English)", "East Asia", ["korean accent", "korean english"]),
            ("CN_EN", "China (English)", "East Asia", ["chinese accent", "mandarin english"]),
            ("VN_EN", "Vietnam (English)", "Southeast Asia", ["vietnamese accent", "vietnamese english"]),
            ("KH_EN", "Cambodia (English)", "Southeast Asia", ["cambodian accent", "khmer english"]),
            ("ID_EN", "Indonesia (English)", "Southeast Asia", ["indonesian accent", "bahasa english"]),
            ("TH_EN", "Thailand (English)", "Southeast Asia", ["thai accent", "thai english"]),
        ]

        for locale_id, name, region, terms in asian_l2:
            self.locales[locale_id] = LocaleConfig(
                locale_id=locale_id,
                tier=1,
                display_name=name,
                language_code="EN",
                search_language="English",
                target_hours=200,  # Higher priority for L2
                use_l2_scoring=True,
                min_quality_score=5.0,
                search_terms=["podcast", "interview", "vlog", "conversation"] + terms,
                platforms=["youtube", "archive", "podcast"],
                region=region,
                notes="L2 English speaker"
            )

        # African L2 English
        african_l2 = [
            ("ZA_EN", "South Africa (English)", ["south african accent", "saffa"]),
            ("KE_EN", "Kenya (English)", ["kenyan accent", "swahili english"]),
            ("NG_EN", "Nigeria (English)", ["nigerian accent", "naija"]),
            ("GH_EN", "Ghana (English)", ["ghanaian accent", "ghanaian english"]),
            ("TZ_EN", "Tanzania (English)", ["tanzanian accent", "swahili english"]),
            ("UG_EN", "Uganda (English)", ["ugandan accent", "ugandan english"]),
            ("CM_EN", "Cameroon (English)", ["cameroonian accent", "cameroon english"]),
            ("ZW_EN", "Zimbabwe (English)", ["zimbabwean accent", "zimbabwe english"]),
        ]

        for locale_id, name, terms in african_l2:
            self.locales[locale_id] = LocaleConfig(
                locale_id=locale_id,
                tier=1,
                display_name=name,
                language_code="EN",
                search_language="English",
                target_hours=150,
                use_l2_scoring=True,
                min_quality_score=5.0,
                search_terms=["podcast", "interview", "radio", "talk"] + terms,
                platforms=["youtube", "archive", "podcast"],
                region="Africa",
                notes="L2 English speaker"
            )

        # Other L2 English
        other_l2 = [
            ("PK_EN", "Pakistan (English)", "South Asia", ["pakistani accent", "urdu english"]),
            ("BD_EN", "Bangladesh (English)", "South Asia", ["bangladeshi accent", "bengali english"]),
            ("LK_EN", "Sri Lanka (English)", "South Asia", ["sri lankan accent", "sinhala english"]),
            ("JM_EN", "Jamaica (English)", "Caribbean", ["jamaican accent", "patois english"]),
            ("TT_EN", "Trinidad & Tobago (English)", "Caribbean", ["trinidadian accent", "trini"]),
            ("BZ_EN", "Belize (English)", "Central America", ["belizean accent", "belizean english"]),
            ("MT_EN", "Malta (English)", "Europe", ["maltese accent", "maltese english"]),
            ("FR_EN", "France (English)", "Europe", ["french accent", "french english"]),
            ("GR_EN", "Greece (English)", "Europe", ["greek accent", "greek english"]),
            ("SE_EN", "Sweden (English)", "Europe", ["swedish accent", "swedish english"]),
            ("AR_EN", "Argentina (English)", "South America", ["argentinian accent", "argentine english"]),
            ("CL_EN", "Chile (English)", "South America", ["chilean accent", "chilean english"]),
            ("CO_EN", "Colombia (English)", "South America", ["colombian accent", "colombian english"]),
            ("DE_EN", "Germany (English)", "Europe", ["german accent", "german english"]),
            ("DK_EN", "Denmark (English)", "Europe", ["danish accent", "danish english"]),
            ("EG_EN", "Egypt (English)", "Middle East", ["egyptian accent", "arabic english"]),
            ("ES_EN", "Spain (English)", "Europe", ["spanish accent", "spanish english"]),
            ("FI_EN", "Finland (English)", "Europe", ["finnish accent", "finnish english"]),
            ("IT_EN", "Italy (English)", "Europe", ["italian accent", "italian english"]),
            ("MX_EN", "Mexico (English)", "North America", ["mexican accent", "mexican english"]),
            ("NO_EN", "Norway (English)", "Europe", ["norwegian accent", "norwegian english"]),
            ("PL_EN", "Poland (English)", "Europe", ["polish accent", "polish english"]),
            ("RU_EN", "Russia (English)", "Europe", ["russian accent", "russian english"]),
            ("SA_EN", "Saudi Arabia (English)", "Middle East", ["saudi accent", "arabic english"]),
            ("TR_EN", "Turkey (English)", "Middle East", ["turkish accent", "turkish english"]),
        ]

        for locale_id, name, region, terms in other_l2:
            self.locales[locale_id] = LocaleConfig(
                locale_id=locale_id,
                tier=1,
                display_name=name,
                language_code="EN",
                search_language="English",
                target_hours=150,
                use_l2_scoring=True,
                min_quality_score=5.0,
                search_terms=["podcast", "interview", "conversation"] + terms,
                platforms=["youtube", "archive", "podcast"],
                region=region,
                notes="L2 English speaker"
            )

    def _initialize_tier2_native_languages(self):
        """Initialize 26 Native language locales."""

        native_languages = [
            ("BN", "Bengali", "bn", ["bengali", "বাংলা"], "South Asia"),
            ("YUE", "Cantonese", "yue", ["cantonese", "粵語", "guangdong"], "East Asia"),
            ("CS", "Czech", "cs", ["czech", "čeština"], "Europe"),
            ("DA", "Danish", "da", ["danish", "dansk"], "Europe"),
            ("NL", "Dutch", "nl", ["dutch", "nederlands"], "Europe"),
            ("ET", "Estonian", "et", ["estonian", "eesti"], "Europe"),
            ("FI", "Finnish", "fi", ["finnish", "suomi"], "Europe"),
            ("HE", "Hebrew", "he", ["hebrew", "עברית"], "Middle East"),
            ("CA", "Catalan", "ca", ["catalan", "català"], "Europe"),
            ("EL", "Greek", "el", ["greek", "ελληνικά"], "Europe"),
            ("HI", "Hindi", "hi", ["hindi", "हिंदी", "hindustani"], "South Asia"),
            ("HU", "Hungarian", "hu", ["hungarian", "magyar"], "Europe"),
            ("ID", "Indonesian", "id", ["indonesian", "bahasa indonesia"], "Southeast Asia"),
            ("KO", "Korean", "ko", ["korean", "한국어", "hangul"], "East Asia"),
            ("MS", "Malay", "ms", ["malay", "bahasa melayu"], "Southeast Asia"),
            ("FA", "Persian", "fa", ["persian", "farsi", "فارسی"], "Middle East"),
            ("PL", "Polish", "pl", ["polish", "polski"], "Europe"),
            ("RO", "Romanian", "ro", ["romanian", "română"], "Europe"),
            ("RU", "Russian", "ru", ["russian", "русский"], "Europe"),
            ("SV", "Swedish", "sv", ["swedish", "svenska"], "Europe"),
            ("TL", "Tagalog", "tl", ["tagalog", "filipino"], "Southeast Asia"),
            ("TA", "Tamil", "ta", ["tamil", "தமிழ்"], "South Asia"),
            ("TE", "Telugu", "te", ["telugu", "తెలుగు"], "South Asia"),
            ("TH", "Thai", "th", ["thai", "ภาษาไทย"], "Southeast Asia"),
            ("TR", "Turkish", "tr", ["turkish", "türkçe"], "Middle East"),
            ("UK", "Ukrainian", "uk", ["ukrainian", "українська"], "Europe"),
            ("VI", "Vietnamese", "vi", ["vietnamese", "tiếng việt"], "Southeast Asia"),
        ]

        for code, name, iso_code, terms, region in native_languages:
            locale_id = f"{code}_NATIVE"
            self.locales[locale_id] = LocaleConfig(
                locale_id=locale_id,
                tier=2,
                display_name=name,
                language_code=code,
                search_language=name,
                target_hours=500,  # 500 hours per language
                use_l2_scoring=False,  # Native speakers, no L2 scoring
                min_quality_score=6.0,
                search_terms=["podcast", "interview", "radio", "conversation"] + terms,
                platforms=["youtube", "archive", "podcast"],
                region=region,
                notes="Native language content, 500hr target"
            )

    def get_locale(self, locale_id: str) -> Optional[LocaleConfig]:
        """Get configuration for a specific locale."""
        return self.locales.get(locale_id)

    def get_tier1_locales(self) -> List[LocaleConfig]:
        """Get all Tier 1 (Accented English) locales."""
        return [loc for loc in self.locales.values() if loc.tier == 1]

    def get_tier2_locales(self) -> List[LocaleConfig]:
        """Get all Tier 2 (Native Language) locales."""
        return [loc for loc in self.locales.values() if loc.tier == 2]

    def get_all_locales(self) -> List[LocaleConfig]:
        """Get all locales."""
        return list(self.locales.values())

    def get_locales_by_region(self, region: str) -> List[LocaleConfig]:
        """Get locales by region."""
        return [loc for loc in self.locales.values() if loc.region == region]

    def list_all_locale_ids(self) -> List[str]:
        """Get list of all locale IDs."""
        return sorted(self.locales.keys())

    def summary(self) -> str:
        """Print summary of locale registry."""
        tier1 = self.get_tier1_locales()
        tier2 = self.get_tier2_locales()

        output = []
        output.append("=" * 60)
        output.append("LOCALE REGISTRY SUMMARY")
        output.append("=" * 60)
        output.append(f"Total Locales: {len(self.locales)}")
        output.append(f"  - Tier 1 (Accented English): {len(tier1)}")
        output.append(f"  - Tier 2 (Native Languages): {len(tier2)}")
        output.append("")

        # Tier 1 breakdown by region
        output.append("TIER 1 - ACCENTED ENGLISH")
        output.append("-" * 60)
        regions = set(loc.region for loc in tier1 if loc.region)
        for region in sorted(regions):
            locs = [loc for loc in tier1 if loc.region == region]
            output.append(f"  {region}: {len(locs)} locales")

        output.append("")
        output.append("TIER 2 - NATIVE LANGUAGES")
        output.append("-" * 60)
        regions = set(loc.region for loc in tier2 if loc.region)
        for region in sorted(regions):
            locs = [loc for loc in tier2 if loc.region == region]
            output.append(f"  {region}: {len(locs)} locales")

        output.append("")
        output.append("TARGET COLLECTION HOURS")
        output.append("-" * 60)
        tier1_hours = sum(loc.target_hours for loc in tier1)
        tier2_hours = sum(loc.target_hours for loc in tier2)
        output.append(f"  Tier 1 Total: {tier1_hours:,} hours")
        output.append(f"  Tier 2 Total: {tier2_hours:,} hours")
        output.append(f"  GRAND TOTAL: {tier1_hours + tier2_hours:,} hours")
        output.append("=" * 60)

        return "\n".join(output)


# Global registry instance
LOCALE_REGISTRY = LocaleRegistry()


if __name__ == "__main__":
    # Test the registry
    registry = LocaleRegistry()
    print(registry.summary())

    print("\n\nSample Locale Configs:")
    print("-" * 60)

    # Show a few examples
    examples = ["IN_EN", "JP_EN", "HI_NATIVE", "RU_NATIVE"]
    for locale_id in examples:
        loc = registry.get_locale(locale_id)
        if loc:
            print(f"\n{loc.locale_id} - {loc.display_name}")
            print(f"  Tier: {loc.tier}")
            print(f"  Language: {loc.search_language}")
            print(f"  Target: {loc.target_hours} hours")
            print(f"  L2 Scoring: {loc.use_l2_scoring}")
            print(f"  Search terms: {', '.join(loc.search_terms[:3])}...")
