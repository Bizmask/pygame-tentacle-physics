import math
import pygame


def solve_fabrik_positions(positions, segment_length, target, iterations=6, tolerance=0.1):
    points = []
    for position in positions:
        points.append(pygame.Vector2(position))
    if len(points) < 2:
        return points

    root = points[0].copy()
    target = pygame.Vector2(target)
    last = len(points) - 1
    total_length = segment_length * last
    axis = target - root
    distance = axis.length()

    if distance >= total_length:
        direction = axis.normalize()
        for index in range(1, len(points)):
            points[index] = root + direction * segment_length * index
        return points

    if distance < 0.000001:
        axis = points[-1] - root
    if axis.length_squared() < 0.000001:
        axis = pygame.Vector2(1, 0)
    axis = axis.normalize()

    largest_offset = 0
    for point in points:
        relative = point - root
        offset = abs(relative.x * axis.y - relative.y * axis.x)
        largest_offset = max(largest_offset, offset)
    if largest_offset < 0.000001:
        perpendicular = pygame.Vector2(-axis.y, axis.x)
        for index in range(1, last):
            bend = math.sin(math.pi * index / last) * 0.5
            points[index] = root + axis * segment_length * index + perpendicular * bend

    for repeat in range(iterations):
        points[-1] = target.copy()
        for index in range(last - 1, -1, -1):
            difference = points[index] - points[index + 1]
            distance = difference.length()
            if distance < 0.000001:
                points[index] = points[index + 1] - axis * segment_length
            else:
                share = segment_length / distance
                points[index] = (1 - share) * points[index + 1] + share * points[index]

        points[0] = root.copy()
        for index in range(last):
            difference = points[index + 1] - points[index]
            distance = difference.length()
            if distance < 0.000001:
                points[index + 1] = points[index] + axis * segment_length
            else:
                share = segment_length / distance
                points[index + 1] = (1 - share) * points[index] + share * points[index + 1]
        if points[-1].distance_to(target) <= tolerance:
            break
    return points
