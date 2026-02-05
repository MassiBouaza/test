import csv
import spacy
from spacy.tokens import DocBin
from pathlib import Path
import re
import sys
from typing import Optional, List, Dict, Tuple

# Import normalize_text from nlp.utils to avoid duplication
sys.path.append(str(Path(__file__).parent.parent))
from nlp.utils import normalize_text


class SpacyConverter:
    def __init__(self, lang: str = "fr"):
        self.nlp = spacy.blank(lang)
        self.errors: List[Dict] = []
        self.stats = {
            'processed': 0,
            'skipped': 0,
            'errors': 0
        }

    def _normalize_for_matching(self, text: str) -> str:
        """Normalize text for entity matching.

        Uses nlp.utils.normalize_text (lowercase + remove accents) and adds:
        - Remove special characters (keep alphanumeric, spaces, hyphens)
        - Normalize spaces
        """
        text = normalize_text(text)
        text = re.sub(r'[^a-z0-9\s-]', '', text)
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def find_entity_position(self, text: str, entity: str) -> Optional[Tuple[int, int]]:
        """Find the character position of an entity in the text.

        First tries exact lowercase matching, then falls back to normalized matching
        (removing accents and special characters) if needed.

        Args:
            text: The full sentence text
            entity: The entity to find (e.g., city name)

        Returns:
            Tuple of (start, end) character positions, or None if not found
        """
        if not entity or entity == "":
            return None

        # Try simple lowercase matching first
        text_lower = text.lower()
        entity_lower = entity.lower()

        start = text_lower.find(entity_lower)
        if start != -1:
            end = start + len(entity)
            return (start, end)

        # Fall back to normalized matching (remove accents, special chars)
        text_norm = self._normalize_for_matching(text)
        entity_norm = self._normalize_for_matching(entity)

        start = text_norm.find(entity_norm)
        if start != -1:
            # Reconstruct original position by counting valid characters
            original_start = 0
            norm_pos = 0

            for i, char in enumerate(text):
                if norm_pos == start:
                    original_start = i
                    break
                if char.lower() in 'abcdefghijklmnopqrstuvwxyz0123456789- ':
                    norm_pos += 1

            original_end = original_start
            matched_length = 0
            for i in range(original_start, len(text)):
                char = text[i]
                if char.lower() in 'abcdefghijklmnopqrstuvwxyz0123456789- ':
                    matched_length += 1
                    if matched_length >= len(entity_norm):
                        original_end = i + 1
                        break
                original_end = i + 1

            return (original_start, original_end)

        return None

    def convert(
            self,
            csv_path: str,
            output_path: str,
            text_column: str = "sentence",
            origin_column: str = "origin",
            destination_column: str = "destination",
            valid_column: Optional[str] = "is_valid",
            include_invalid: bool = False,
            origin_label: str = "LOC_ORIGIN",
            destination_label: str = "LOC_DEST",
            verbose: bool = True
    ) -> Dict:
        csv_path = Path(csv_path)
        output_path = Path(output_path)

        output_path.parent.mkdir(parents=True, exist_ok=True)

        self.errors = []
        self.stats = {'processed': 0, 'skipped': 0, 'errors': 0}

        doc_bin = DocBin()

        with open(csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)

            for idx, row in enumerate(reader, start=2):
                if valid_column and valid_column in row:
                    is_valid = row[valid_column] == '1'

                    if not include_invalid and not is_valid:
                        self.stats['skipped'] += 1
                        continue
                else:
                    is_valid = True

                text = row[text_column]
                origin = row[origin_column].strip() if row.get(origin_column) else None
                destination = row[destination_column].strip() if row.get(destination_column) else None

                if not is_valid:
                    doc = self.nlp.make_doc(text)
                    doc_bin.add(doc)
                    self.stats['processed'] += 1
                    continue

                if not origin or not destination:
                    self.stats['skipped'] += 1
                    continue

                origin_pos = self.find_entity_position(text, origin)
                dest_pos = self.find_entity_position(text, destination)

                doc = self.nlp.make_doc(text)
                ents = []

                # Log if entities not found, but continue processing
                if origin_pos is None or dest_pos is None:
                    self.errors.append({
                        'line': idx,
                        'text': text,
                        'origin': origin,
                        'destination': destination,
                        'origin_found': origin_pos is not None,
                        'dest_found': dest_pos is not None,
                        'reason': 'entity not found in text (likely due to noise/typos)'
                    })
                    # Add doc without annotations for training on noisy data
                    doc_bin.add(doc)
                    self.stats['processed'] += 1
                    self.stats['errors'] += 1
                    continue

                # Try to create spans
                origin_span = doc.char_span(
                    origin_pos[0],
                    origin_pos[1],
                    label=origin_label,
                    alignment_mode="expand"
                )
                dest_span = doc.char_span(
                    dest_pos[0],
                    dest_pos[1],
                    label=destination_label,
                    alignment_mode="expand"
                )

                # Log if char_span failed, but add doc without annotations
                if origin_span is None or dest_span is None:
                    self.errors.append({
                        'line': idx,
                        'text': text,
                        'origin': origin,
                        'destination': destination,
                        'origin_span': origin_span is not None,
                        'dest_span': dest_span is not None,
                        'reason': 'char_span failed (tokenization alignment issue)'
                    })
                    # Add doc without annotations
                    doc_bin.add(doc)
                    self.stats['processed'] += 1
                    self.stats['errors'] += 1
                    continue

                # Successfully found both entities
                ents.append(origin_span)
                ents.append(dest_span)

                try:
                    doc.ents = ents
                    doc_bin.add(doc)
                    self.stats['processed'] += 1
                except Exception as e:
                    self.errors.append({
                        'line': idx,
                        'text': text,
                        'origin': origin,
                        'destination': destination,
                        'error': str(e)
                    })
                    # Add doc without annotations even on exception
                    doc_bin.add(doc)
                    self.stats['processed'] += 1
                    self.stats['errors'] += 1

        doc_bin.to_disk(output_path)

        if verbose:
            self._print_report(csv_path, output_path)

        return {
            'stats': self.stats,
            'errors': self.errors,
            'output_file': str(output_path)
        }

    def _print_report(self, input_path: Path, output_path: Path):
        print(f"\n{'=' * 60}")
        print(f"Conversion terminée : {input_path.name}")
        print(f"{'=' * 60}")
        print(f"  ✅ Phrases traitées : {self.stats['processed']}")
        print(f"  ⏭️  Phrases ignorées : {self.stats['skipped']}")
        print(f"  ❌ Erreurs : {self.stats['errors']}")
        print(f"  📁 Fichier créé : {output_path}")

        if self.errors:
            print(f"\n{'=' * 60}")
            print(f"Détails des {len(self.errors)} erreurs :")
            print(f"{'=' * 60}")

            for i, error in enumerate(self.errors[:5], 1):
                print(f"\n  Erreur {i} (ligne {error['line']}) :")
                print(f"    Texte : {error['text']}")
                print(f"    Origin : {error['origin']}")
                print(f"    Destination : {error['destination']}")
                if 'reason' in error:
                    print(f"    Raison : {error['reason']}")
                if 'error' in error:
                    print(f"    Erreur : {error['error']}")

            if len(self.errors) > 5:
                print(f"\n  ... et {len(self.errors) - 5} autres erreurs")

        print(f"\n{'=' * 60}\n")

    def convert_multiple(
            self,
            csv_files: Dict[str, str],
            output_dir: str,
            **kwargs
    ) -> Dict[str, Dict]:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        results = {}

        for name, csv_path in csv_files.items():
            output_path = output_dir / f"{name}.spacy"
            result = self.convert(csv_path, output_path, **kwargs)
            results[name] = result

        self._print_summary(results)

        return results

    def _print_summary(self, results: Dict[str, Dict]):
        print(f"\n{'=' * 60}")
        print("RÉSUMÉ GLOBAL")
        print(f"{'=' * 60}")

        total_processed = sum(r['stats']['processed'] for r in results.values())
        total_skipped = sum(r['stats']['skipped'] for r in results.values())
        total_errors = sum(r['stats']['errors'] for r in results.values())

        print(f"\nTotal sur {len(results)} fichiers :")
        print(f"  ✅ Phrases traitées : {total_processed}")
        print(f"  ⏭️  Phrases ignorées : {total_skipped}")
        print(f"  ❌ Erreurs totales : {total_errors}")

        print(f"\nDétails par fichier :")
        for name, result in results.items():
            print(f"  • {name}.spacy : {result['stats']['processed']} phrases")

        print(f"\n{'=' * 60}\n")


if __name__ == "__main__":
    """Example usage: convert train/val/test datasets to spaCy format."""
    from pathlib import Path

    base_dir = Path(__file__).parent.parent
    converter = SpacyConverter(lang="fr")

    # Convert all datasets
    files = {
        "train": str(base_dir / "datasets" / "train_full.csv"),
        "val": str(base_dir / "datasets" / "val_full.csv"),
        "test": str(base_dir / "datasets" / "test_full.csv")
    }

    results = converter.convert_multiple(
        csv_files=files,
        output_dir=str(base_dir / "datasets" / "spacy" ),
        text_column="sentence",
        origin_column="origin",
        destination_column="destination",
        valid_column="is_valid",
        include_invalid=True,
        origin_label="LOC_ORIGIN",
        destination_label="LOC_DEST",
        verbose=True
    )

    print("\n✅ Conversion terminée avec succès !")
    print(f"📁 Fichiers .spacy sauvegardés dans {base_dir / 'datasets' / 'spacy' }")