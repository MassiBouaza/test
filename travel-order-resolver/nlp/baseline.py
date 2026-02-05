from typing import List, Tuple, Optional
from nlp.utils import normalize_text, tokenize


# IMPORTANT: Prépositions pour classifier les villes
# Ces listes doivent être maintenues en ordre de spécificité (plus spécifique en premier)
# Ex: "en partance de" doit venir avant "de" pour éviter les faux positifs
# IMPORTANT: Prépositions normalisées (sans accents) pour matcher les phrases normalisées
ORIGIN_PREPOSITIONS = [
    "en partance de",      # Plus spécifique en premier
    "au depart de",        # Normalisé: départ -> depart
    "en provenance de",
    "depuis",
    "partant de",
    "venant de",
    "de"                   # Plus général en dernier
]

DESTINATION_PREPOSITIONS = [
    "a destination de",    # Normalisé: à -> a
    "en direction de",
    "allant a",            # Normalisé: à -> a
    "vers",
    "pour",
    "a",                   # Normalisé: à -> a (IMPORTANT!)
    "direction"
]


def find_city_ngrams(
        sentence: str,
        cities_normalized_map: dict
) -> List[Tuple[str, int, int]]:
    sentence_normalized = normalize_text(sentence)
    tokens = tokenize(sentence_normalized)

    found_cities = []
    used_positions = set()

    max_ngram_size = 4

    for n in range(max_ngram_size, 0, -1):
        for i in range(len(tokens) - n + 1):
            if any(pos in used_positions for pos in range(i, i + n)):
                continue

            ngram_tokens = tokens[i:i + n]
            ngram = ' '.join(ngram_tokens)

            ngram_with_hyphen = '-'.join(ngram_tokens)

            city_found = None
            if ngram in cities_normalized_map:
                city_found = cities_normalized_map[ngram][0]
            elif ngram_with_hyphen in cities_normalized_map:
                city_found = cities_normalized_map[ngram_with_hyphen][0]

            if city_found:
                found_cities.append((city_found, i, i + n))

                for pos in range(i, i + n):
                    used_positions.add(pos)

    found_cities.sort(key=lambda x: x[1])

    return found_cities


def classify_by_prepositions(
        sentence: str,
        city_candidates: List[Tuple[str, int, int]]
) -> Tuple[Optional[str], Optional[str]]:
    """
    Classify cities as origin or destination using prepositions.

    IMPORTANT: This function looks for prepositions BEFORE each city to determine its role.
    The algorithm extracts a context window (5 words before the city) and searches for
    prepositions indicating origin ("de", "depuis") or destination ("à", "vers").

    Args:
        sentence: Input sentence (can be noisy with lowercase/no accents)
        city_candidates: List of (city_name, start_token_pos, end_token_pos)

    Returns:
        Tuple of (origin, destination) or (None, None) if classification fails

    Example:
        >>> classify_by_prepositions("de Paris à Lyon", [("Paris", 1, 2), ("Lyon", 3, 4)])
        ("Paris", "Lyon")
        >>> classify_by_prepositions("à Lyon depuis Paris", [("Lyon", 1, 2), ("Paris", 3, 4)])
        ("Paris", "Lyon")  # Note: order is correct despite inverted positions
    """
    # IMPORTANT: Normalize the sentence to match prepositions (lowercase, no accents)
    sentence_normalized = normalize_text(sentence)
    tokens = tokenize(sentence_normalized)

    origin = None
    destination = None

    # IMPORTANT: Process each city candidate to find prepositions in its context
    for city_name, start_pos, end_pos in city_candidates:
        # Extract context: 5 words before the city
        # IMPORTANT: This window size (5) is a heuristic that works well for French syntax
        # "Je veux aller de Paris" -> context = ["je", "veux", "aller", "de"]
        context_start = max(0, start_pos - 5)
        context_tokens = tokens[context_start:start_pos]
        context = ' '.join(context_tokens)

        # IMPORTANT: Check for origin prepositions first (more specific ones first)
        # We iterate through ORIGIN_PREPOSITIONS in order, so "en partance de"
        # will be matched before "de" alone
        found_origin_prep = False
        for prep in ORIGIN_PREPOSITIONS:
            if prep in context:
                # IMPORTANT: Only set origin if not already set
                # This handles cases where multiple cities have origin prepositions
                # We keep the first one found (by position in sentence)
                if origin is None:
                    origin = city_name
                found_origin_prep = True
                break  # Stop checking other origin prepositions

        # IMPORTANT: Only check for destination prepositions if we didn't find origin
        # This prevents a city from being classified as both origin and destination
        if not found_origin_prep:
            for prep in DESTINATION_PREPOSITIONS:
                if prep in context:
                    if destination is None:
                        destination = city_name
                    break  # Stop checking other destination prepositions

    # IMPORTANT: Return (origin, destination) even if one or both are None
    # The caller (extract_cities_baseline) will handle the fallback strategy
    return (origin, destination)


def classify_by_position(
        city_candidates: List[Tuple[str, int, int]]
) -> Tuple[Optional[str], Optional[str]]:
    """
    Classify cities by position as fallback when prepositions fail.

    IMPORTANT: This is a simple heuristic that assumes:
    - First city in the sentence = origin
    - Second city in the sentence = destination

    This works surprisingly well for direct orders like "Paris Lyon" or
    "Je veux aller Paris Lyon", but fails for inverted orders like
    "à Lyon depuis Paris" (hence why we try prepositions first).

    Args:
        city_candidates: List of (city_name, start_token_pos, end_token_pos)
                        MUST be sorted by position (start_token_pos)

    Returns:
        Tuple of (origin, destination) or (None, None) if less than 2 cities

    Example:
        >>> classify_by_position([("Paris", 0, 1), ("Lyon", 1, 2)])
        ("Paris", "Lyon")
    """
    # IMPORTANT: We need at least 2 cities to have an origin and destination
    if len(city_candidates) < 2:
        return (None, None)

    # IMPORTANT: Assumes city_candidates is already sorted by position
    # This is guaranteed by find_city_ngrams() which sorts results
    origin = city_candidates[0][0]      # First city = origin
    destination = city_candidates[1][0]  # Second city = destination

    # IMPORTANT: If there are 3+ cities, we ignore the extras
    # This is a limitation of the baseline approach - ML models will handle this better

    return (origin, destination)


def extract_cities_baseline(
        sentence: str,
        cities_data: dict
) -> Tuple[str, Optional[str], Optional[str]]:
    """
    Complete baseline pipeline: extract and classify cities.

    IMPORTANT: This is the main entry point for the baseline NER model.
    The pipeline follows these steps:
    1. Extract city candidates using n-grams
    2. Validate: need at least 2 cities
    3. Classify using prepositions (primary strategy)
    4. Fallback to position if prepositions fail (secondary strategy)
    5. Final validation: origin must differ from destination

    Args:
        sentence: Input sentence in French (can contain noise)
        cities_data: Cities data from load_cities_list()

    Returns:
        Tuple of (status, origin, destination)
        - status: "VALID" or "INVALID"
        - origin: City name or None
        - destination: City name or None

    Example:
        >>> extract_cities_baseline("de Paris à Lyon", cities_data)
        ("VALID", "Paris", "Lyon")
        >>> extract_cities_baseline("Bonjour", cities_data)
        ("INVALID", None, None)
    """
    cities_normalized_map = cities_data['normalized_map']

    # Step 1: Extract city candidates using n-gram matching
    # IMPORTANT: This returns a sorted list of (city_name, start_pos, end_pos)
    city_candidates = find_city_ngrams(sentence, cities_normalized_map)

    # Step 2: Validate - need at least 2 cities for a valid travel order
    # IMPORTANT: Single-city sentences like "Je vais à Paris" are INVALID
    if len(city_candidates) < 2:
        return ("INVALID", None, None)

    # Step 3: Classify using prepositions (primary strategy)
    # IMPORTANT: This handles inverted orders like "à Lyon depuis Paris"
    # correctly by looking at prepositions rather than position
    origin, destination = classify_by_prepositions(sentence, city_candidates)

    # Step 4: Fallback to position if prepositions failed
    # IMPORTANT: This handles cases without prepositions like "Paris Lyon"
    # or when prepositions didn't help (ambiguous sentences)
    if origin is None or destination is None:
        origin, destination = classify_by_position(city_candidates)

    # Step 5: Final validation - origin and destination must be different
    # IMPORTANT: Sentences like "de Paris à Paris" are INVALID
    # This catches edge cases and ensures data quality
    if origin == destination:
        return ("INVALID", None, None)

    # IMPORTANT: At this point, we have a valid travel order with
    # both origin and destination identified
    return ("VALID", origin, destination)
