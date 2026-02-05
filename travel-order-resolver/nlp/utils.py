import unicodedata
import re
import json
from typing import List, Dict, Set


def remove_accents(text: str) -> str:
    nfd = unicodedata.normalize('NFD', text)
    return ''.join(char for char in nfd if unicodedata.category(char) != 'Mn')


def normalize_text(text: str) -> str:
    text = text.lower()
    text = remove_accents(text)
    return text


def tokenize(text: str) -> List[str]:
    text = re.sub(r'[^\w\s\-]', ' ', text)
    tokens = text.split()
    return tokens


def load_cities_list(path: str) -> Dict[str, Set[str]]:
    with open(path, 'r', encoding='utf-8') as f:
        cities_data = json.load(f)

    if 'all_cities' in cities_data:
        all_cities = cities_data['all_cities']
    else:
        all_cities = list(set(
            cities_data.get('major_cities', []) +
            cities_data.get('ambiguous_cities', []) +
            cities_data.get('compound_cities', []) +
            cities_data.get('common_word_cities', []) +
            cities_data.get('small_cities', [])
        ))

    cities_normalized = {}
    for city in all_cities:
        normalized = normalize_text(city)
        if normalized not in cities_normalized:
            cities_normalized[normalized] = []
        cities_normalized[normalized].append(city)

    return {
        'original': all_cities,
        'normalized_map': cities_normalized
    }