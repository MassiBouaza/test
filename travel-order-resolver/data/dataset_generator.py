import json
import random
import unicodedata
from pathlib import Path
from typing import List, Tuple, Dict

random.seed(42)


class DatasetGenerator:
    def __init__(self, templates_path: str, cities_path: str):
        with open(templates_path, 'r', encoding='utf-8') as f:
            templates_data = json.load(f)
            self.valid_templates = templates_data['valid_templates']
            self.invalid_templates = templates_data['invalid_templates']

        with open(cities_path, 'r', encoding='utf-8') as f:
            cities_data = json.load(f)

            if 'all_cities' in cities_data:
                self.all_cities = cities_data['all_cities']
                self.major_cities = cities_data.get('major_cities', [])
                self.ambiguous_cities = cities_data.get('ambiguous_cities', [])
                self.compound_cities = cities_data.get('compound_cities', [])
                self.simple_cities = cities_data.get('simple_cities', [])
                self.first_names = cities_data.get('first_names', [])
            else:
                self.major_cities = cities_data['major_cities']
                self.ambiguous_cities = cities_data['ambiguous_cities']
                self.compound_cities = cities_data['compound_cities']
                self.common_word_cities = cities_data.get('common_word_cities', [])
                self.small_cities = cities_data.get('small_cities', [])
                self.first_names = cities_data['first_names']

                self.all_cities = list(set(
                    self.major_cities +
                    self.ambiguous_cities +
                    self.compound_cities +
                    self.common_word_cities +
                    self.small_cities
                ))

    def remove_accents(self, text: str) -> str:
        nfd = unicodedata.normalize('NFD', text)
        return ''.join(char for char in nfd if unicodedata.category(char) != 'Mn')

    def add_typos(self, text: str) -> str:
        typos_map = {
            'a': ['à', 'â', 'q'],
            'e': ['é', 'è', 'ê', 'ë', 'r'],
            'i': ['î', 'ï', 'u'],
            'o': ['ô', 'ö', 'p'],
            'u': ['û', 'ù', 'ü', 'i'],
            'c': ['ç', 'v'],
            's': ['z'],
            't': ['y'],
            'n': ['m'],
            'l': ['ll', 'i'],
            'r': ['rr'],
        }

        if random.random() > 0.7:
            return text

        words = text.split()
        if not words:
            return text

        word_idx = random.randint(0, len(words) - 1)
        word = words[word_idx]

        if len(word) < 3:
            return text

        char_idx = random.randint(1, len(word) - 2)
        char = word[char_idx].lower()

        if char in typos_map:
            replacement = random.choice(typos_map[char])
            word = word[:char_idx] + replacement + word[char_idx + 1:]
            words[word_idx] = word

        return ' '.join(words)

    def apply_noise(self, text: str, noise_level: str = 'none') -> str:
        if noise_level == 'none':
            return text

        if noise_level == 'no_caps':
            return text.lower()

        if noise_level == 'no_accents':
            return self.remove_accents(text)

        if noise_level == 'typos':
            return self.add_typos(text)

        if noise_level == 'all':
            text = text.lower()
            text = self.remove_accents(text)
            text = self.add_typos(text)
            return text

        return text

    def generate_valid_sentence(
            self,
            template: str,
            noise_level: str = 'none'
    ) -> Tuple[str, str, str]:
        if '{name1}' in template and '{name2}' in template:
            name1 = random.choice(self.first_names)
            name2 = random.choice(self.first_names)
            while name2 == name1:
                name2 = random.choice(self.first_names)

            origin = random.choice(self.all_cities)
            destination = random.choice(self.all_cities)
            while destination == origin:
                destination = random.choice(self.all_cities)

            sentence = template.format(
                origin=origin,
                destination=destination,
                name1=name1,
                name2=name2
            )

        elif '{name1}' in template:
            name1 = random.choice(self.first_names)
            origin = random.choice(self.all_cities)
            destination = random.choice(self.all_cities)
            while destination == origin:
                destination = random.choice(self.all_cities)

            sentence = template.format(
                origin=origin,
                destination=destination,
                name1=name1
            )

        else:
            origin = random.choice(self.all_cities)
            destination = random.choice(self.all_cities)
            while destination == origin:
                destination = random.choice(self.all_cities)

            sentence = template.format(
                origin=origin,
                destination=destination
            )

        sentence = self.apply_noise(sentence, noise_level)

        return sentence, origin, destination

    def generate_invalid_sentence(
            self,
            template: str,
            noise_level: str = 'none'
    ) -> str:
        sentence = template
        sentence = self.apply_noise(sentence, noise_level)
        return sentence

    def generate_single_city_sentence(
            self,
            noise_level: str = 'none'
    ) -> str:
        patterns = [
            "Je veux aller à {city}",
            "Comment aller à {city}",
            "Je cherche {city}",
            "Train pour {city}",
            "Billet pour {city}",
            "Je pars à {city}",
            "Direction {city}"
        ]

        pattern = random.choice(patterns)
        city = random.choice(self.all_cities)
        sentence = pattern.format(city=city)
        sentence = self.apply_noise(sentence, noise_level)

        return sentence

    def generate_dataset(
            self,
            num_valid: int = 8000,
            num_invalid: int = 2000,
            noise_ratio: float = 0.3
    ) -> List[Dict]:
        dataset = []
        sentence_id = 1

        num_noisy = int(num_valid * noise_ratio)
        num_clean = num_valid - num_noisy

        noise_types = ['no_caps', 'no_accents', 'typos', 'all']

        for _ in range(num_clean):
            template = random.choice(self.valid_templates)
            sentence, origin, destination = self.generate_valid_sentence(
                template,
                noise_level='none'
            )

            dataset.append({
                'sentence_id': f"{sentence_id:06d}",
                'sentence': sentence,
                'origin': origin,
                'destination': destination,
                'is_valid': True,
                'noise_type': 'none'
            })
            sentence_id += 1

        for _ in range(num_noisy):
            template = random.choice(self.valid_templates)
            noise_type = random.choice(noise_types)
            sentence, origin, destination = self.generate_valid_sentence(
                template,
                noise_level=noise_type
            )

            dataset.append({
                'sentence_id': f"{sentence_id:06d}",
                'sentence': sentence,
                'origin': origin,
                'destination': destination,
                'is_valid': True,
                'noise_type': noise_type
            })
            sentence_id += 1

        num_pure_invalid = num_invalid // 2
        num_single_city = num_invalid - num_pure_invalid

        for _ in range(num_pure_invalid):
            template = random.choice(self.invalid_templates)
            noise_type = random.choice(['none'] + noise_types)
            sentence = self.generate_invalid_sentence(template, noise_type)

            dataset.append({
                'sentence_id': f"{sentence_id:06d}",
                'sentence': sentence,
                'origin': None,
                'destination': None,
                'is_valid': False,
                'noise_type': noise_type
            })
            sentence_id += 1

        for _ in range(num_single_city):
            noise_type = random.choice(['none'] + noise_types)
            sentence = self.generate_single_city_sentence(noise_type)

            dataset.append({
                'sentence_id': f"{sentence_id:06d}",
                'sentence': sentence,
                'origin': None,
                'destination': None,
                'is_valid': False,
                'noise_type': noise_type
            })
            sentence_id += 1

        random.shuffle(dataset)

        return dataset

    def split_dataset(
            self,
            dataset: List[Dict],
            train_ratio: float = 0.7,
            val_ratio: float = 0.15,
            test_ratio: float = 0.15
    ) -> Tuple[List[Dict], List[Dict], List[Dict]]:
        assert abs(train_ratio + val_ratio + test_ratio - 1.0) < 0.001

        total = len(dataset)
        train_size = int(total * train_ratio)
        val_size = int(total * val_ratio)

        train_data = dataset[:train_size]
        val_data = dataset[train_size:train_size + val_size]
        test_data = dataset[train_size + val_size:]

        return train_data, val_data, test_data

    def save_dataset(
            self,
            dataset: List[Dict],
            output_path: str
    ):
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("sentence_id,sentence,origin,destination,is_valid,noise_type\n")
            for item in dataset:
                origin = item['origin'] if item['origin'] else ''
                destination = item['destination'] if item['destination'] else ''
                is_valid = '1' if item['is_valid'] else '0'

                sentence_escaped = item['sentence'].replace('"', '""')

                f.write(
                    f"{item['sentence_id']},"
                    f'"{sentence_escaped}",'
                    f"{origin},"
                    f"{destination},"
                    f"{is_valid},"
                    f"{item['noise_type']}\n"
                )

    def save_nlp_format(
            self,
            dataset: List[Dict],
            output_path: str
    ):
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write("id,text\n")
            for item in dataset:
                sentence_escaped = item['sentence'].replace('"', '""')
                f.write(f'{item["sentence_id"]},"{sentence_escaped}"\n')

    def generate_statistics(self, dataset: List[Dict]) -> Dict:
        stats = {
            'total': len(dataset),
            'valid': sum(1 for item in dataset if item['is_valid']),
            'invalid': sum(1 for item in dataset if not item['is_valid']),
            'noise_distribution': {},
            'city_frequency': {}
        }

        for item in dataset:
            noise_type = item['noise_type']
            stats['noise_distribution'][noise_type] = \
                stats['noise_distribution'].get(noise_type, 0) + 1

            if item['origin']:
                stats['city_frequency'][item['origin']] = \
                    stats['city_frequency'].get(item['origin'], 0) + 1
            if item['destination']:
                stats['city_frequency'][item['destination']] = \
                    stats['city_frequency'].get(item['destination'], 0) + 1

        return stats


def main():
    base_dir = Path(__file__).parent.parent

    generator = DatasetGenerator(
        templates_path=str(base_dir / 'data' / 'raw' / 'templates.json'),
        cities_path=str(base_dir / 'data' / 'processed' / 'cities_list.json')
    )

    print("Génération du dataset...")
    dataset = generator.generate_dataset(
        num_valid=8000,
        num_invalid=2000,
        noise_ratio=0.3
    )

    print(f"Dataset généré : {len(dataset)} phrases")

    print("Split du dataset...")
    train_data, val_data, test_data = generator.split_dataset(dataset)

    print(f"Train: {len(train_data)}, Val: {len(val_data)}, Test: {len(test_data)}")

    datasets_dir = base_dir / 'datasets'
    datasets_dir.mkdir(exist_ok=True)

    print("Sauvegarde des datasets complets...")
    generator.save_dataset(train_data, str(datasets_dir / 'train_full.csv'))
    generator.save_dataset(val_data, str(datasets_dir / 'val_full.csv'))
    generator.save_dataset(test_data, str(datasets_dir / 'test_full.csv'))

    print("Sauvegarde des datasets au format NLP...")
    generator.save_nlp_format(train_data, str(datasets_dir / 'train.csv'))
    generator.save_nlp_format(val_data, str(datasets_dir / 'val.csv'))
    generator.save_nlp_format(test_data, str(datasets_dir / 'test.csv'))

    print("\nStatistiques du dataset complet:")
    stats = generator.generate_statistics(dataset)
    print(f"Total: {stats['total']}")
    print(f"Valide: {stats['valid']}")
    print(f"Invalide: {stats['invalid']}")
    print(f"\nDistribution du bruit:")
    for noise_type, count in stats['noise_distribution'].items():
        print(f"  {noise_type}: {count}")

    print(f"\nTop 10 villes les plus fréquentes:")
    sorted_cities = sorted(
        stats['city_frequency'].items(),
        key=lambda x: x[1],
        reverse=True
    )
    for city, count in sorted_cities[:10]:
        print(f"  {city}: {count}")

    print("\n✅ Dataset généré avec succès !")
    print(f"📁 Fichiers sauvegardés dans {datasets_dir}")


if __name__ == '__main__':
    main()