from collections import defaultdict
import csv


class StopTime:
    def __init__(self, trip_id, arrival_time, departure_time, stop_id, stop_sequence):
        self.trip_id = trip_id
        self.arrival_time = arrival_time
        self.departure_time = departure_time
        self.stop_id = stop_id
        self.stop_sequence = stop_sequence


def parse_time(time_str):
    hours, minutes, seconds = map(int, time_str.split(':'))
    return hours * 60 + minutes


def calculate_duration(departure, arrival):
    return parse_time(arrival) - parse_time(departure)


def clean_stop_id(stop_id):
    return (stop_id
            .replace('StopPoint:OCETrain TER-', '')
            .replace('StopPoint:OCENavette-', '')
            .replace('StopPoint:OCETGV INOUI-', ''))


def analyze_and_export(file_path, output_csv='connections.csv', output_stations='stations.csv'):
    trip_stops = defaultdict(list)
    connections = []
    unique_stations = set()

    print('📖 Lecture du fichier stop_times.txt...')

    with open(file_path, 'r', encoding='utf-8') as f:
        next(f)

        for line in f:
            parts = line.strip().split(',')
            if len(parts) < 5:
                continue

            trip_id, arrival_time, departure_time, stop_id, stop_sequence = parts[:5]

            if not trip_id or not arrival_time or not stop_id:
                continue

            clean_id = clean_stop_id(stop_id)
            unique_stations.add(clean_id)

            stop = StopTime(
                trip_id=trip_id,
                arrival_time=arrival_time,
                departure_time=departure_time,
                stop_id=clean_id,
                stop_sequence=int(stop_sequence)
            )

            trip_stops[trip_id].append(stop)

    print('🔗 Calcul des connexions directes...')

    for trip_id, stops in trip_stops.items():
        stops.sort(key=lambda x: x.stop_sequence)

        for i in range(len(stops) - 1):
            current = stops[i]
            next_stop = stops[i + 1]

            duration = calculate_duration(current.departure_time, next_stop.arrival_time)

            if duration > 0:
                connections.append({
                    'from_stop_id': current.stop_id,
                    'to_stop_id': next_stop.stop_id,
                    'duration_minutes': duration,
                    'trip_id': trip_id
                })

    connection_map = {}

    for conn in connections:
        key = (conn['from_stop_id'], conn['to_stop_id'])

        if key not in connection_map:
            connection_map[key] = {
                'from_stop_id': conn['from_stop_id'],
                'to_stop_id': conn['to_stop_id'],
                'count': 1,
                'min_duration': conn['duration_minutes'],
                'max_duration': conn['duration_minutes'],
                'durations': [conn['duration_minutes']]
            }
        else:
            connection_map[key]['count'] += 1
            connection_map[key]['min_duration'] = min(connection_map[key]['min_duration'], conn['duration_minutes'])
            connection_map[key]['max_duration'] = max(connection_map[key]['max_duration'], conn['duration_minutes'])
            connection_map[key]['durations'].append(conn['duration_minutes'])

    print(f'\n💾 Export des connexions vers {output_csv}...')

    with open(output_csv, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow([
            'from_stop_id',
            'to_stop_id',
            'frequency',
            'min_duration_minutes',
            'max_duration_minutes',
            'avg_duration_minutes'
        ])

        for data in connection_map.values():
            avg_duration = sum(data['durations']) / len(data['durations'])
            writer.writerow([
                data['from_stop_id'],
                data['to_stop_id'],
                data['count'],
                data['min_duration'],
                data['max_duration'],
                round(avg_duration, 1)
            ])

    print(f'✅ {len(connection_map)} connexions exportées')

    print(f'\n💾 Export des gares vers {output_stations}...')

    with open(output_stations, 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(['stop_id'])

        for station_id in sorted(unique_stations):
            writer.writerow([station_id])

    print(f'✅ {len(unique_stations)} gares exportées')

    print('\n📊 STATISTIQUES GLOBALES')
    print('=' * 50)
    print(f"Nombre de trajets (trips): {len(trip_stops)}")
    print(f"Nombre total d'arrêts: {sum(len(stops) for stops in trip_stops.values())}")
    print(f"Nombre de gares uniques: {len(unique_stations)}")
    print(f"Nombre de connexions directes: {len(connections)}")
    print(f"Nombre de liaisons uniques: {len(connection_map)}")

    print('\n🔗 TOP 10 LIAISONS LES PLUS FRÉQUENTES')
    print('=' * 50)

    top_connections = sorted(
        connection_map.values(),
        key=lambda x: x['count'],
        reverse=True
    )[:10]

    for idx, data in enumerate(top_connections, 1):
        avg_duration = sum(data['durations']) / len(data['durations'])
        print(f"{idx}. {data['from_stop_id']} → {data['to_stop_id']}")
        print(f"   Fréquence: {data['count']} trains/jour")
        print(f"   Durée: {data['min_duration']}-{data['max_duration']} min (moy: {avg_duration:.1f} min)\n")

    print('\n🎯 PROCHAINE ÉTAPE')
    print('=' * 50)
    print('1. Télécharge le dataset des gares voyageurs depuis:')
    print('   https://ressources.data.sncf.com/explore/dataset/gares-de-voyageurs/download')
    print('2. Lance le script de croisement pour enrichir les données')


if __name__ == '__main__':
    analyze_and_export('raw/stop_times.txt', 'raw/connections.csv', 'raw/stations.csv')