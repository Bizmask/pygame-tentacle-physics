import csv
import json
import math
import os
import statistics
import time

os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'

import pygame

from tentacle_demo import DT, MAX_BEND, NODE_RADIUS, World


def target_at(step):
    seconds = step * DT
    return pygame.Vector2(630 + 16 * math.sin(seconds * 0.8),
                          430 + 20 * math.cos(seconds * 0.6))


def measure_quality(world, target):
    length_error = 0
    length_count = 0
    bend_violation = 0
    target_error = 0
    penetration = 0
    penetrating_nodes = 0
    for index in range(len(world.tentacles)):
        chain = world.tentacles[index]
        target_error += (chain.nodes[-1].position - world.target_for(index, target)).length()
        for node_index in range(len(chain.nodes) - 1):
            difference = chain.nodes[node_index + 1].position - chain.nodes[node_index].position
            length_error += abs(difference.length() - chain.segment_length)
            length_count += 1
        for node_index in range(1, len(chain.nodes) - 1):
            first = chain.nodes[node_index].position - chain.nodes[node_index - 1].position
            second = chain.nodes[node_index + 1].position - chain.nodes[node_index].position
            if first.length_squared() > 0.0001 and second.length_squared() > 0.0001:
                angle = first.angle_to(second)
                angle = abs((angle + 180) % 360 - 180)
                bend_violation = max(bend_violation, angle - MAX_BEND)
        for node in chain.nodes:
            if node.pinned:
                continue
            depth = world.obstacle_radius + NODE_RADIUS - (node.position - world.obstacle_center).length()
            penetration = max(penetration, depth)
            if depth > 0.000001:
                penetrating_nodes += 1
    return length_error / length_count, bend_violation, target_error / len(world.tentacles), penetration, penetrating_nodes


def benchmark_case(count, mode, iterations):
    repeat_times = []
    repeat_lengths = []
    repeat_targets = []
    max_bend = 0
    max_penetration = 0
    contact_samples = 0
    for repeat in range(3):
        world = World(count, mode, iterations)
        times = []
        lengths = []
        targets = []
        for step in range(360):
            target = target_at(step)
            start = time.perf_counter()
            world.step(DT, target)
            elapsed_ms = (time.perf_counter() - start) * 1000
            if step >= 120:
                times.append(elapsed_ms)
                quality = measure_quality(world, target)
                lengths.append(quality[0])
                targets.append(quality[2])
                max_bend = max(max_bend, quality[1])
                max_penetration = max(max_penetration, quality[3])
                contact_samples += quality[4]
        repeat_times.append(sum(times) / len(times))
        repeat_lengths.append(sum(lengths) / len(lengths))
        repeat_targets.append(sum(targets) / len(targets))
    return {
        'mode': mode,
        'tentacles': count,
        'iterations': iterations,
        'solver': 'FABRIK' if mode == 'I' else 'Verlet + constraints',
        'tentacle_dynamics': mode != 'I',
        'bend_constraint': mode in ['B', 'C', 'D'],
        'target_guidance': mode in ['C', 'D', 'I'],
        'circle_collision': mode == 'D',
        'iteration_rule': 'max_passes_until_0.1px' if mode == 'I' else 'fixed_passes',
        'physics_ms_median': round(statistics.median(repeat_times), 4),
        'physics_ms_min': round(min(repeat_times), 4),
        'physics_ms_max': round(max(repeat_times), 4),
        'mean_length_error_px': round(statistics.mean(repeat_lengths), 4),
        'max_bend_violation_deg': round(max_bend, 4),
        'mean_target_error_px': round(statistics.mean(repeat_targets), 4),
        'max_node_penetration_px': round(max_penetration, 4),
        'penetrating_node_samples': contact_samples,
    }


def main():
    results = []
    cases = []
    for count in [1, 10, 30]:
        for mode in ['A', 'B', 'C', 'D', 'I']:
            cases.append((count, mode, 6))
    for iterations in [1, 3, 10]:
        cases.append((10, 'D', iterations))
    for count, mode, iterations in cases:
        row = benchmark_case(count, mode, iterations)
        results.append(row)
        print(row, flush=True)
    os.makedirs('output/final', exist_ok=True)
    with open('output/final/benchmark_results.csv', 'w', newline='', encoding='utf-8-sig') as file:
        writer = csv.DictWriter(file, fieldnames=list(results[0].keys()))
        writer.writeheader()
        writer.writerows(results)
    with open('output/final/benchmark_results.json', 'w', encoding='utf-8') as file:
        json.dump(results, file, ensure_ascii=False, indent=2)


if __name__ == '__main__':
    main()
