import csv
import math
import sys
import time
import pygame


WIDTH = 1000
HEIGHT = 700
FPS = 60
DT = 1 / FPS
NODE_RADIUS = 3
MAX_BEND = 35
DAMPING = 0.98
GRAVITY = 180
TARGET_STRENGTH = 0.08
BACKGROUND = (22, 30, 46)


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


class Node:
    def __init__(self, position, pinned=False):
        self.position = pygame.Vector2(position)
        self.previous_position = pygame.Vector2(position)
        self.pinned = pinned


class RigidBody:
    def __init__(self, position):
        self.position = pygame.Vector2(position)
        self.velocity = pygame.Vector2(0, 0)
        self.angle = 0
        self.angular_velocity = 0
        self.mass = 4
        self.radius = 32
        self.inertia = self.mass * self.radius * self.radius / 2

    def integrate(self, dt, force, torque):
        acceleration = pygame.Vector2(force) / self.mass
        self.velocity += acceleration * dt
        self.velocity *= DAMPING
        self.position += self.velocity * dt
        self.angular_velocity += torque / self.inertia * dt
        self.angular_velocity *= DAMPING
        self.angle += self.angular_velocity * dt
        for axis, limit in [(0, WIDTH), (1, HEIGHT)]:
            if self.position[axis] < self.radius:
                self.position[axis] = self.radius
                self.velocity[axis] = 0
            elif self.position[axis] > limit - self.radius:
                self.position[axis] = limit - self.radius
                self.velocity[axis] = 0

    def anchor_at(self, angle):
        direction = pygame.Vector2(math.cos(angle + self.angle),
                                   math.sin(angle + self.angle))
        return self.position + direction * self.radius


class Tentacle:
    def __init__(self, anchor, angle, node_count=12, segment_length=18):
        self.segment_length = segment_length
        self.local_angle = angle
        self.nodes = []
        direction = pygame.Vector2(math.cos(angle), math.sin(angle))
        for index in range(node_count):
            position = pygame.Vector2(anchor) + direction * segment_length * index
            self.nodes.append(Node(position, index == 0))

    def set_anchor(self, position):
        self.nodes[0].position = pygame.Vector2(position)
        self.nodes[0].previous_position = pygame.Vector2(position)

    def integrate_verlet(self, dt):
        gravity = pygame.Vector2(0, GRAVITY)
        for node in self.nodes:
            if not node.pinned:
                old_position = node.position.copy()
                movement = node.position - node.previous_position
                node.position += movement * DAMPING + gravity * dt * dt
                node.previous_position = old_position

    def guide_tip_to_target(self, target):
        tip = self.nodes[-1]
        tip.position += (pygame.Vector2(target) - tip.position) * TARGET_STRENGTH

    def solve_fabrik(self, target, iterations=6):
        positions = [node.position for node in self.nodes]
        positions = solve_fabrik_positions(positions, self.segment_length, target, iterations)
        for index in range(len(self.nodes)):
            self.nodes[index].position = positions[index]
            self.nodes[index].previous_position = positions[index].copy()

    def satisfy_distance(self):
        for index in range(len(self.nodes) - 1):
            first = self.nodes[index]
            second = self.nodes[index + 1]
            difference = second.position - first.position
            distance = difference.length()
            if distance > 0.0001:
                correction = difference * (distance - self.segment_length) / distance
                if first.pinned:
                    second.position -= correction
                else:
                    first.position += correction / 2
                    second.position -= correction / 2

    def satisfy_bend(self):
        minimum = 2 * self.segment_length * math.cos(math.radians(MAX_BEND / 2))
        for index in range(len(self.nodes) - 2):
            first = self.nodes[index]
            third = self.nodes[index + 2]
            difference = third.position - first.position
            distance = difference.length()
            if distance < minimum:
                if distance < 0.0001:
                    direction = pygame.Vector2(1, 0)
                else:
                    direction = difference / distance
                correction = direction * (minimum - distance)
                if first.pinned:
                    third.position += correction
                else:
                    first.position -= correction / 2
                    third.position += correction / 2

    def resolve_circle_collision(self, center, radius):
        for node in self.nodes:
            if not node.pinned:
                difference = node.position - center
                distance = difference.length()
                if distance < radius + NODE_RADIUS:
                    if distance < 0.0001:
                        direction = pygame.Vector2(1, 0)
                    else:
                        direction = difference / distance
                    node.position = pygame.Vector2(center) + direction * (radius + NODE_RADIUS)

    def update(self, dt, target, obstacle_center, obstacle_radius, mode, iterations):
        if mode == 'I':
            self.solve_fabrik(target, iterations)
            return
        self.integrate_verlet(dt)
        if mode == 'C' or mode == 'D':
            self.guide_tip_to_target(target)
        for repeat in range(iterations):
            self.satisfy_distance()
            if mode != 'A':
                self.satisfy_bend()
            if mode == 'D':
                self.resolve_circle_collision(obstacle_center, obstacle_radius)

    def draw(self, screen, show_nodes):
        for index in range(len(self.nodes) - 1):
            width = max(3, 11 - index)
            start = self.nodes[index].position
            end = self.nodes[index + 1].position
            pygame.draw.line(screen, (108, 209, 188), start, end, width)
            pygame.draw.circle(screen, (108, 209, 188), start, width // 2)
        if show_nodes:
            for node in self.nodes:
                pygame.draw.circle(screen, (255, 216, 126), node.position, NODE_RADIUS)


class World:
    def __init__(self, count=10, mode='D', iterations=6):
        self.body = RigidBody((430, 350))
        self.mode = mode
        self.iterations = iterations
        self.obstacle_center = pygame.Vector2(630, 430)
        self.obstacle_radius = 48
        self.tentacles = []
        for index in range(count):
            angle = 2 * math.pi * index / count
            anchor = self.body.anchor_at(angle)
            self.tentacles.append(Tentacle(anchor, angle))

    def target_for(self, index, target):
        angle = 2 * math.pi * index / len(self.tentacles)
        offset = pygame.Vector2(math.cos(angle), math.sin(angle)) * 28
        return pygame.Vector2(target) + offset

    def step(self, dt, target, force=(0, 0), torque=0):
        self.body.integrate(dt, force, torque)
        for index in range(len(self.tentacles)):
            tentacle = self.tentacles[index]
            tentacle.set_anchor(self.body.anchor_at(tentacle.local_angle))
            goal = self.target_for(index, target)
            tentacle.update(dt, goal, self.obstacle_center, self.obstacle_radius,
                            self.mode, self.iterations)


def draw_world(screen, world, target, show_nodes):
    screen.fill(BACKGROUND)
    pygame.draw.circle(screen, (164, 85, 98), world.obstacle_center, world.obstacle_radius)
    pygame.draw.circle(screen, (247, 167, 146), world.obstacle_center, world.obstacle_radius, 2)
    pygame.draw.circle(screen, (252, 221, 121), target, 8, 2)
    for tentacle in world.tentacles:
        tentacle.draw(screen, show_nodes)
    pygame.draw.circle(screen, (68, 163, 155), world.body.position, world.body.radius)
    for x in (-11, 11):
        eye = pygame.Vector2(x, -9).rotate(math.degrees(world.body.angle))
        pygame.draw.circle(screen, (245, 246, 240), world.body.position + eye, 7)
        pygame.draw.circle(screen, (22, 30, 46), world.body.position + eye + (2, 0), 3)


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('2D Tentacle Physics')
    clock = pygame.time.Clock()
    world = World()
    show_nodes = True
    accumulator = 0
    running = True
    while running:
        elapsed = min(clock.tick(FPS) / 1000, 0.05)
        accumulator += elapsed
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key in (pygame.K_a, pygame.K_b, pygame.K_c, pygame.K_d, pygame.K_i):
                    world = World(len(world.tentacles), pygame.key.name(event.key).upper(), world.iterations)
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    count = [1, 10, 30][event.key - pygame.K_1]
                    world = World(count, world.mode, world.iterations)
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_KP_PLUS:
                    world.iterations = min(20, world.iterations + 1)
                elif event.key == pygame.K_MINUS or event.key == pygame.K_KP_MINUS:
                    world.iterations = max(1, world.iterations - 1)
                elif event.key == pygame.K_SPACE:
                    show_nodes = not show_nodes
                elif event.key == pygame.K_r:
                    world = World(len(world.tentacles), world.mode, world.iterations)
        keys = pygame.key.get_pressed()
        force = pygame.Vector2(keys[pygame.K_RIGHT] - keys[pygame.K_LEFT],
                               keys[pygame.K_DOWN] - keys[pygame.K_UP]) * 1200
        torque = (keys[pygame.K_e] - keys[pygame.K_q]) * 5000
        target = pygame.Vector2(pygame.mouse.get_pos())
        while accumulator >= DT:
            world.step(DT, target, force, torque)
            accumulator -= DT
        draw_world(screen, world, target, show_nodes)
        pygame.display.flip()
    pygame.quit()


def measure():
    cases = [(10, mode) for mode in ['A', 'B', 'C', 'D', 'I']] + [(1, 'D'), (30, 'D')]
    rows = []
    for count, mode in cases:
        world = World(count, mode, 6)
        total_time = 0
        length_error = 0
        target_error = 0
        for step in range(300):
            seconds = step * DT
            target = pygame.Vector2(630 + 16 * math.sin(seconds * 0.8),
                                    430 + 20 * math.cos(seconds * 0.6))
            start = time.perf_counter()
            world.step(DT, target)
            elapsed = time.perf_counter() - start
            if step >= 60:
                total_time += elapsed
                for index, tentacle in enumerate(world.tentacles):
                    target_error += tentacle.nodes[-1].position.distance_to(world.target_for(index, target))
                    for i in range(len(tentacle.nodes) - 1):
                        distance = tentacle.nodes[i].position.distance_to(tentacle.nodes[i + 1].position)
                        length_error += abs(distance - tentacle.segment_length)
        links = count * (len(world.tentacles[0].nodes) - 1)
        row = [mode, count, round(total_time * 1000 / 240, 4),
               round(length_error / (240 * links), 4), round(target_error / (240 * count), 4)]
        rows.append(row)
        print(*row, flush=True)
    with open('benchmark_results.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['mode', 'tentacles', 'physics_ms', 'length_error_px', 'target_error_px'])
        writer.writerows(rows)


if __name__ == '__main__':
    if '--measure' in sys.argv:
        measure()
    else:
        main()
