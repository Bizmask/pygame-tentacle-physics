import math
import pygame
import time
from fabrik_ik import solve_fabrik_positions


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
        if self.position.x < self.radius:
            self.position.x = self.radius
            self.velocity.x = 0
        if self.position.x > WIDTH - self.radius:
            self.position.x = WIDTH - self.radius
            self.velocity.x = 0
        if self.position.y < self.radius:
            self.position.y = self.radius
            self.velocity.y = 0
        if self.position.y > HEIGHT - self.radius:
            self.position.y = HEIGHT - self.radius
            self.velocity.y = 0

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
        positions = []
        for node in self.nodes:
            positions.append(node.position)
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


def draw_world(screen, world, target, show_nodes, font, small_font, fps, physics_ms):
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
    names = {'A': 'Verlet + distance', 'B': '+ bend limit',
             'C': '+ target', 'D': '+ circle collision',
             'I': 'FABRIK (no gravity / collision)'}
    status = world.mode + '  ' + names[world.mode]
    screen.blit(font.render(status, True, (235, 239, 245)), (20, 18))
    status = f'Tentacles: {len(world.tentacles)}   Iterations: {world.iterations}'
    status += f'   FPS: {fps:.0f}   Physics: {physics_ms:.2f} ms'
    screen.blit(small_font.render(status, True, (200, 212, 225)), (20, 53))
    lines = ['Arrows: move   Q/E: rotate   Mouse: target',
             'A/B/C/D: physics   I: IK   1/2/3: 1/10/30 tentacles',
             '+/-: iterations   SPACE: nodes   R: reset   ESC: quit']
    for index in range(len(lines)):
        screen.blit(small_font.render(lines[index], True, (200, 212, 225)),
                    (20, HEIGHT - 80 + index * 23))


def main():
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption('2D Tentacle Physics')
    clock = pygame.time.Clock()
    font = pygame.font.SysFont('Arial', 26)
    small_font = pygame.font.SysFont('Arial', 18)
    world = World()
    show_nodes = True
    accumulator = 0
    physics_ms = 0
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
                    if event.key == pygame.K_1:
                        count = 1
                    elif event.key == pygame.K_2:
                        count = 10
                    else:
                        count = 30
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
        force = pygame.Vector2(0, 0)
        torque = 0
        if keys[pygame.K_LEFT]:
            force.x -= 1200
        if keys[pygame.K_RIGHT]:
            force.x += 1200
        if keys[pygame.K_UP]:
            force.y -= 1200
        if keys[pygame.K_DOWN]:
            force.y += 1200
        if keys[pygame.K_q]:
            torque -= 5000
        if keys[pygame.K_e]:
            torque += 5000
        target = pygame.Vector2(pygame.mouse.get_pos())
        steps = 0
        start = time.perf_counter()
        while accumulator >= DT:
            world.step(DT, target, force, torque)
            accumulator -= DT
            steps += 1
        if steps > 0:
            physics_ms = (time.perf_counter() - start) * 1000 / steps
        draw_world(screen, world, target, show_nodes, font, small_font,
                   clock.get_fps(), physics_ms)
        pygame.display.flip()
    pygame.quit()


if __name__ == '__main__':
    main()
