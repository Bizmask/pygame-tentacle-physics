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

    def update(self, dt, target, iterations):
        self.integrate_verlet(dt)
        self.guide_tip_to_target(target)
        for repeat in range(iterations):
            self.satisfy_distance()
            self.satisfy_bend()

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
    def __init__(self, count=10, iterations=6):
        self.body = RigidBody((430, 350))
        self.iterations = iterations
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
            tentacle.update(dt, goal, self.iterations)


def draw_world(screen, world, target, show_nodes):
    screen.fill(BACKGROUND)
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
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    count = [1, 10, 30][event.key - pygame.K_1]
                    world = World(count, world.iterations)
                elif event.key == pygame.K_EQUALS or event.key == pygame.K_KP_PLUS:
                    world.iterations = min(20, world.iterations + 1)
                elif event.key == pygame.K_MINUS or event.key == pygame.K_KP_MINUS:
                    world.iterations = max(1, world.iterations - 1)
                elif event.key == pygame.K_SPACE:
                    show_nodes = not show_nodes
                elif event.key == pygame.K_r:
                    world = World(len(world.tentacles), world.iterations)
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
    cases = [(1, 6), (10, 6), (30, 6), (10, 1), (10, 3), (10, 10)]
    rows = []
    for count, iterations in cases:
        world = World(count, iterations)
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
        row = [count, iterations, round(total_time * 1000 / 240, 4),
               round(length_error / (240 * links), 4), round(target_error / (240 * count), 4)]
        rows.append(row)
        print(*row, flush=True)
    with open('benchmark_results.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['tentacles', 'iterations', 'physics_ms', 'length_error_px', 'target_error_px'])
        writer.writerows(rows)


if __name__ == '__main__':
    if '--measure' in sys.argv:
        measure()
    else:
        main()
