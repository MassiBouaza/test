"""
Evaluation script for baseline NER model.

Compares predictions from main_baseline.py with ground truth labels.
Calculates metrics: accuracy, precision, recall, F1, robustness to noise.

Usage:
    python evaluation/evaluate.py
"""

import csv
import json
from pathlib import Path
from collections import defaultdict
from datetime import datetime


def load_predictions(pred_file):
    """
    Load predictions from CSV file.

    Args:
        pred_file: Path to predictions CSV (sentence_id,origin,destination)

    Returns:
        Dict mapping sentence_id to (origin, destination)
    """
    predictions = {}
    with open(pred_file, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        next(reader)  # Skip header
        for row in reader:
            if len(row) < 3:
                continue
            sentence_id = row[0]
            origin = row[1] if row[1] and row[1] != 'INVALID' else None
            destination = row[2] if len(row) > 2 and row[2] else None
            predictions[sentence_id] = (origin, destination)
    return predictions


def load_ground_truth(gt_file):
    """
    Load ground truth from full CSV file.

    Args:
        gt_file: Path to ground truth CSV with annotations

    Returns:
        Dict mapping sentence_id to ground truth data
    """
    ground_truth = {}
    with open(gt_file, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            sentence_id = row['sentence_id']
            origin = row['origin'] if row['origin'] else None
            destination = row['destination'] if row['destination'] else None
            is_valid = row['is_valid'] == '1'
            noise_type = row['noise_type']

            ground_truth[sentence_id] = {
                'origin': origin,
                'destination': destination,
                'is_valid': is_valid,
                'noise_type': noise_type,
                'sentence': row['sentence']
            }
    return ground_truth


def evaluate(predictions, ground_truth):
    """
    Calculate evaluation metrics.

    Args:
        predictions: Dict of predictions
        ground_truth: Dict of ground truth

    Returns:
        Dict with all metrics
    """
    total = 0
    correct_both = 0
    correct_origin = 0
    correct_destination = 0

    # By noise type
    by_noise = defaultdict(lambda: {'total': 0, 'correct': 0})

    # By validity
    true_positives = 0  # Correctly predicted as valid
    true_negatives = 0  # Correctly predicted as invalid
    false_positives = 0  # Predicted valid but is invalid
    false_negatives = 0  # Predicted invalid but is valid

    for sent_id, gt in ground_truth.items():
        if sent_id not in predictions:
            continue

        pred_origin, pred_destination = predictions[sent_id]
        gt_origin = gt['origin']
        gt_destination = gt['destination']
        noise_type = gt['noise_type']
        is_valid = gt['is_valid']

        total += 1

        # Check if prediction is marked as valid/invalid
        pred_is_valid = pred_origin is not None and pred_destination is not None

        # Validity metrics
        if is_valid and pred_is_valid:
            true_positives += 1
        elif not is_valid and not pred_is_valid:
            true_negatives += 1
        elif not is_valid and pred_is_valid:
            false_positives += 1
        elif is_valid and not pred_is_valid:
            false_negatives += 1

        # Accuracy metrics (only for valid sentences)
        if is_valid and pred_is_valid:
            # Both origin and destination correct
            if pred_origin == gt_origin and pred_destination == gt_destination:
                correct_both += 1
                by_noise[noise_type]['correct'] += 1

            # Origin correct
            if pred_origin == gt_origin:
                correct_origin += 1

            # Destination correct
            if pred_destination == gt_destination:
                correct_destination += 1

        by_noise[noise_type]['total'] += 1

    # Calculate metrics
    accuracy_both = (correct_both / total * 100) if total > 0 else 0
    accuracy_origin = (correct_origin / total * 100) if total > 0 else 0
    accuracy_destination = (correct_destination / total * 100) if total > 0 else 0

    # Precision/Recall/F1 for validity detection
    precision = (true_positives / (true_positives + false_positives) * 100) if (true_positives + false_positives) > 0 else 0
    recall = (true_positives / (true_positives + false_negatives) * 100) if (true_positives + false_negatives) > 0 else 0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0

    results = {
        'timestamp': datetime.now().isoformat(),
        'total': total,
        'correct_both': correct_both,
        'correct_origin': correct_origin,
        'correct_destination': correct_destination,
        'accuracy_both': accuracy_both,
        'accuracy_origin': accuracy_origin,
        'accuracy_destination': accuracy_destination,
        'validity_detection': {
            'true_positives': true_positives,
            'true_negatives': true_negatives,
            'false_positives': false_positives,
            'false_negatives': false_negatives,
            'precision': precision,
            'recall': recall,
            'f1': f1
        },
        'by_noise': {
            noise_type: {
                'total': stats['total'],
                'correct': stats['correct'],
                'accuracy': (stats['correct'] / stats['total'] * 100) if stats['total'] > 0 else 0
            }
            for noise_type, stats in by_noise.items()
        }
    }

    return results


def print_results(results):
    """Print results in a formatted table."""
    print("\n" + "=" * 70)
    print("📊 RÉSULTATS DE LA BASELINE")
    print("=" * 70)

    print(f"\n🎯 Métriques globales :")
    print(f"   Total de phrases                  : {results['total']}")
    print(f"   Accuracy (origine ET destination) : {results['accuracy_both']:.2f}%")
    print(f"   Accuracy origine seule            : {results['accuracy_origin']:.2f}%")
    print(f"   Accuracy destination seule        : {results['accuracy_destination']:.2f}%")

    print(f"\n🔍 Détection de validité :")
    vd = results['validity_detection']
    print(f"   Précision  : {vd['precision']:.2f}%")
    print(f"   Rappel     : {vd['recall']:.2f}%")
    print(f"   F1-Score   : {vd['f1']:.2f}%")
    print(f"   Vrais positifs  : {vd['true_positives']}")
    print(f"   Vrais négatifs  : {vd['true_negatives']}")
    print(f"   Faux positifs   : {vd['false_positives']}")
    print(f"   Faux négatifs   : {vd['false_negatives']}")

    print(f"\n🔊 Robustesse au bruit :")
    for noise_type, stats in sorted(results['by_noise'].items()):
        print(f"   {noise_type:15} : {stats['accuracy']:5.2f}% ({stats['correct']:4}/{stats['total']:4} phrases)")

    print("\n" + "=" * 70)


def main():
    """Main evaluation function."""
    base_dir = Path(__file__).parent.parent

    # Paths
    predictions_file = base_dir / 'results' / 'baseline_predictions.csv'
    ground_truth_file = base_dir / 'datasets' / 'test_full.csv'
    metrics_file = base_dir / 'results' / 'baseline_metrics.json'

    # Check files exist
    if not predictions_file.exists():
        print(f"❌ Fichier de prédictions non trouvé : {predictions_file}")
        print("\n💡 Générez d'abord les prédictions avec :")
        print("   python main_baseline.py")
        return 1

    if not ground_truth_file.exists():
        print(f"❌ Fichier de ground truth non trouvé : {ground_truth_file}")
        print("\n💡 Générez d'abord les datasets avec :")
        print("   python data/dataset_generator.py")
        return 1

    # Load data
    print("📂 Chargement des données...")
    predictions = load_predictions(predictions_file)
    ground_truth = load_ground_truth(ground_truth_file)

    print(f"   Prédictions : {len(predictions)}")
    print(f"   Ground truth : {len(ground_truth)}")

    # Evaluate
    print("\n🔬 Évaluation en cours...")
    results = evaluate(predictions, ground_truth)

    # Print results
    print_results(results)

    # Save metrics
    print(f"\n💾 Sauvegarde des métriques dans {metrics_file}...")
    with open(metrics_file, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)

    print(f"✅ Métriques sauvegardées")

    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
