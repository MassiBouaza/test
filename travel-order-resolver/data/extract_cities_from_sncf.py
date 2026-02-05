"""
Extract and simplify cities from SNCF stations CSV.

This script reads the SNCF stations CSV file and:
1. Extracts all unique station names
2. Simplifies station names to city names (e.g., "Paris Gare du Nord" → "Paris")
3. Creates categories (major cities, ambiguous cities, compound cities)
4. Generates city-to-stations mapping for future pathfinding (Phase 6-7)
5. Outputs to data/processed/cities_list.json

Usage:
    python data/extract_cities_from_sncf.py
"""

import pandas as pd
import json
import re
from pathlib import Path
from collections import defaultdict


def extract_city_from_station(station_name: str) -> str:
    """
    Extract city name from station name.

    Examples:
        "Paris Gare du Nord" → "Paris"
        "Lyon Part-Dieu" → "Lyon"
        "Aix-en-Provence TGV" → "Aix-en-Provence"

    Args:
        station_name: Full station name from SNCF data

    Returns:
        Simplified city name
    """
    station_name = station_name.strip()

    # Special cases for major cities with multiple stations
    special_cases = {
        'Paris Austerlitz': 'Paris',
        'Paris Bercy Bourgogne - Pays d\'Auvergne': 'Paris',
        'Paris Est': 'Paris',
        'Paris Gare de Lyon': 'Paris',
        'Paris Gare du Nord': 'Paris',
        'Paris Montparnasse': 'Paris',
        'Paris Saint-Lazare': 'Paris',
        'Lyon Gorge de Loup': 'Lyon',
        'Lyon Jean Macé': 'Lyon',
        'Lyon Part Dieu': 'Lyon',
        'Lyon Perrache': 'Lyon',
        'Lyon Saint-Exupéry TGV': 'Lyon',
        'Lyon Saint-Paul': 'Lyon',
        'Lyon Vaise': 'Lyon',
        'Marseille Blancarde': 'Marseille',
        'Marseille Saint-Charles': 'Marseille',
        'Toulouse Matabiau': 'Toulouse',
        'Bordeaux Saint-Jean': 'Bordeaux',
        'Lille Flandres': 'Lille',
        'Lille Europe': 'Lille',
    }

    if station_name in special_cases:
        return special_cases[station_name]

    # Pattern matching for common station name formats
    patterns = [
        (r'^(.+?) TGV$', 1),                    # "Aix-en-Provence TGV" → "Aix-en-Provence"
        (r'^(.+?) Aéroport', 1),                # "Lyon Aéroport" → "Lyon"
        (r'^(.+?) - .+$', 1),                   # "City - Description" → "City"
        (r'^(.+?) (Gare|Saint-|Maître|Centre)', 1),  # "Bordeaux Gare" → "Bordeaux"
    ]

    for pattern, group_idx in patterns:
        match = re.match(pattern, station_name)
        if match:
            city = match.group(group_idx).strip()
            return city

    # If no pattern matches, return as-is
    return station_name


def extract_cities_from_sncf_csv(csv_path: Path, output_path: Path):
    """
    Main function to extract and simplify cities from SNCF CSV.

    Args:
        csv_path: Path to gares_sncf.csv
        output_path: Path to output JSON file
    """
    print("🚂 Extraction des villes depuis les gares SNCF\n")

    # Read CSV
    df = pd.read_csv(csv_path, delimiter=';', encoding='utf-8')

    print(f"📊 Colonnes disponibles : {df.columns.tolist()}\n")

    # Extract station names from 'Nom' column
    commune_col = 'Nom'
    print(f"Utilisation de la colonne : {commune_col}\n")

    all_stations = df[commune_col].dropna().unique().tolist()
    all_stations = [station.strip() for station in all_stations
                   if isinstance(station, str) and station.strip()]
    all_stations = sorted(set(all_stations))

    print(f"📊 {len(all_stations)} gares trouvées\n")

    # Map each station to its city
    city_to_stations = defaultdict(set)

    for station in all_stations:
        city = extract_city_from_station(station)
        city_to_stations[city].add(station)

    cities_simple = sorted(city_to_stations.keys())

    print(f"✅ {len(cities_simple)} villes uniques extraites\n")

    # Show conversion examples
    print("📝 Exemples de conversion :")
    examples = [
        "Paris Gare du Nord",
        "Lyon Part-Dieu",
        "Marseille Saint-Charles",
        "Bordeaux Saint-Jean",
        "Aix-en-Provence TGV",
        "Strasbourg",
    ]

    for station in examples:
        if station in all_stations:
            city = extract_city_from_station(station)
            print(f"   {station:40} → {city}")

    # Categorize cities
    major_cities = [
        "Paris", "Marseille", "Lyon", "Toulouse", "Nice", "Nantes",
        "Strasbourg", "Montpellier", "Bordeaux", "Lille", "Rennes"
    ]
    major_cities = [c for c in major_cities if c in cities_simple]

    # Ambiguous cities (also common first names)
    common_first_names = [
        "Albert", "Florence", "Paris", "Lourdes", "Victor", "Martin",
        "Georges", "Paul", "Pierre", "Jean", "Marc", "Léon"
    ]
    ambiguous_cities = [name for name in common_first_names if name in cities_simple]

    # Compound cities (with hyphens or spaces)
    compound_cities = [c for c in cities_simple if '-' in c or ' ' in c]

    # Simple cities (single word, not major or ambiguous)
    simple_cities = [c for c in cities_simple
                    if c not in major_cities and c not in ambiguous_cities
                    and '-' not in c and ' ' not in c]

    # Show multi-station cities
    print("\n" + "=" * 70)
    print("🔍 Gares avec plusieurs stations (top 10) :")
    print("=" * 70)

    multi_station_cities = {city: list(stations)
                           for city, stations in city_to_stations.items()
                           if len(stations) > 1}
    sorted_multi = sorted(multi_station_cities.items(),
                         key=lambda x: len(x[1]), reverse=True)[:10]

    for city, stations in sorted_multi:
        print(f"\n{city} ({len(stations)} gares) :")
        for station in sorted(stations):
            print(f"   - {station}")

    # Prepare output data
    simplified_data = {
        "all_cities": cities_simple,
        "major_cities": major_cities,
        "ambiguous_cities": ambiguous_cities,
        "compound_cities": compound_cities,
        "simple_cities": simple_cities[:100],  # Limit for dataset generation
        "first_names": [
            "Albert", "Florence", "Paris", "Lourdes", "Victor", "Martin",
            "Georges", "Paul", "Pierre", "Jean", "Marc", "Sophie", "Marie",
            "Julie", "Thomas", "Lucas", "Emma", "Léa", "Manon", "Camille"
        ],
        "city_to_stations_mapping": {
            city: sorted(list(stations))
            for city, stations in city_to_stations.items()
            if len(stations) > 1
        }
    }

    # Save to JSON
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(simplified_data, f, ensure_ascii=False, indent=2)

    # Print statistics
    print(f"\n{'=' * 70}")
    print(f"✅ Fichier sauvegardé : {output_path}")
    print(f"{'=' * 70}")
    print(f"\n📊 Statistiques :")
    print(f"   Villes totales : {len(simplified_data['all_cities'])}")
    print(f"   Villes majeures : {len(simplified_data['major_cities'])}")
    print(f"   Villes ambiguës : {len(simplified_data['ambiguous_cities'])}")
    print(f"   Villes composées : {len(simplified_data['compound_cities'])}")
    print(f"   Villes simples : {len(simplified_data['simple_cities'])}")
    print(f"   Villes avec plusieurs gares : {len(simplified_data['city_to_stations_mapping'])}")

    print(f"\n💡 Note : Le mapping ville→gares est conservé dans 'city_to_stations_mapping'")
    print(f"   pour la Phase 6-7 (Pathfinding)")


def main():
    """Main entry point."""
    base_dir = Path(__file__).parent

    # Input: raw SNCF CSV
    csv_path = base_dir / 'raw' / 'gares_sncf.csv'

    if not csv_path.exists():
        print(f"❌ Fichier non trouvé : {csv_path}")
        print(f"\n📥 Pour utiliser ce script :")
        print(f"1. Télécharge le CSV depuis :")
        print(f"   https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/export/")
        print(f"2. Sauvegarde-le dans : data/raw/gares_sncf.csv")
        print(f"3. Relance ce script")
        return

    # Output: processed cities list
    output_path = base_dir / 'processed' / 'cities_list.json'

    try:
        extract_cities_from_sncf_csv(csv_path, output_path)
        print("\n✅ Extraction terminée avec succès !")
    except Exception as e:
        print(f"\n❌ Erreur lors de l'extraction : {e}")
        raise


if __name__ == '__main__':
    main()
