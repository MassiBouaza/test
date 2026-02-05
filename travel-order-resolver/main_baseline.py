"""
Baseline NLP entry point for extracting origin/destination from travel sentences.

Usage:
    # With file argument
    python main_baseline.py datasets/test.csv

    # With stdin
    cat datasets/test.csv | python main_baseline.py

    # Default (uses datasets/test.csv)
    python main_baseline.py

Output:
    results/baseline_predictions.csv with format:
    sentence_id,origin,destination
    000001,Paris,Lyon
    000002,INVALID,
"""

import sys
import csv
from pathlib import Path
from nlp.baseline import extract_cities_baseline
from nlp.utils import load_cities_list


def main():
    """Main entry point for baseline predictions."""
    base_dir = Path(__file__).parent

    # Determine input source
    if len(sys.argv) > 1:
        input_file = sys.argv[1]
        use_stdin = False
    else:
        # Default to test dataset
        input_file = str(base_dir / 'datasets' / 'test.csv')
        use_stdin = False

    # Output path
    results_dir = base_dir / 'results'
    results_dir.mkdir(exist_ok=True)
    output_file = results_dir / 'baseline_predictions.csv'

    # Load cities data
    print("📂 Chargement de la liste des villes...")
    cities_path = base_dir / 'data' / 'processed' / 'cities_list.json'
    try:
        cities_data = load_cities_list(str(cities_path))
        print(f"✅ {len(cities_data['original'])} villes chargées\n")
    except FileNotFoundError:
        print(f"❌ Fichier non trouvé : {cities_path}")
        print("\n💡 Assurez-vous d'avoir généré les villes avec :")
        print("   python data/extract_cities_from_sncf.py")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erreur lors du chargement des villes : {e}")
        sys.exit(1)

    # Process input
    predictions = []
    processed = 0
    valid_count = 0
    invalid_count = 0
    f_in = None

    try:
        if use_stdin:
            print("📖 Lecture depuis stdin...")
            reader = csv.reader(sys.stdin)
            next(reader)  # Skip header
        else:
            print(f"📖 Lecture de {input_file}...")
            if not Path(input_file).exists():
                print(f"❌ Fichier non trouvé : {input_file}")
                sys.exit(1)
            f_in = open(input_file, 'r', encoding='utf-8')
            reader = csv.reader(f_in)
            next(reader)  # Skip header

        # Process each row
        for row in reader:
            if len(row) < 2:
                continue

            sentence_id = row[0]
            sentence = row[1]

            # Extract origin and destination
            status, origin, destination = extract_cities_baseline(
                sentence,
                cities_data
            )

            if status == "VALID":
                predictions.append([sentence_id, origin, destination])
                valid_count += 1
            else:
                predictions.append([sentence_id, "INVALID", ""])
                invalid_count += 1

            processed += 1

            # Progress indicator
            if processed % 100 == 0:
                print(f"   Traité {processed} phrases...")

        if not use_stdin and f_in is not None:
            f_in.close()

    except KeyboardInterrupt:
        print("\n⚠️  Interrompu par l'utilisateur")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Erreur lors du traitement : {e}")
        sys.exit(1)

    # Write predictions
    print(f"\n💾 Écriture des prédictions dans {output_file}...")
    try:
        with open(output_file, 'w', encoding='utf-8', newline='') as f_out:
            writer = csv.writer(f_out)
            writer.writerow(['sentence_id', 'origin', 'destination'])
            writer.writerows(predictions)
    except Exception as e:
        print(f"❌ Erreur lors de l'écriture : {e}")
        sys.exit(1)

    # Summary
    print("\n" + "=" * 70)
    print("✅ PRÉDICTIONS GÉNÉRÉES")
    print("=" * 70)
    print(f"   Phrases traitées : {processed}")
    print(f"   Valides          : {valid_count} ({valid_count/processed*100:.1f}%)")
    print(f"   Invalides        : {invalid_count} ({invalid_count/processed*100:.1f}%)")
    print(f"   Fichier          : {output_file}")
    print("=" * 70)

    print("\n💡 Pour évaluer les résultats :")
    print("   python evaluation/evaluate.py")


if __name__ == '__main__':
    main()
