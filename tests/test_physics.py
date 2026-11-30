import math
import os
import unittest
from unittest.mock import patch

import pygame
import tentacle_demo

from tentacle_demo import DT, MAX_BEND, NODE_RADIUS, Tentacle, World


class PhysicsBehaviorTests(unittest.TestCase):
    def test_main_event_controls(self):
        keys = [pygame.K_c, pygame.K_3, pygame.K_SPACE,
                pygame.K_EQUALS, pygame.K_MINUS, pygame.K_r]
        events = []
        for key in keys:
            events.append([pygame.event.Event(pygame.KEYDOWN, key=key)])
        events.append([pygame.event.Event(pygame.QUIT)])
        captured = []

        def capture(screen, world, target, show_nodes, font, small_font, fps, physics_ms):
            captured.append((world.mode, len(world.tentacles), world.iterations, show_nodes))

        with patch.dict(os.environ, {'SDL_VIDEODRIVER': 'dummy'}):
            with patch('tentacle_demo.pygame.event.get', side_effect=events):
                with patch('tentacle_demo.pygame.mouse.get_pos', return_value=(600, 390)):
                    with patch('tentacle_demo.draw_world', side_effect=capture):
                        tentacle_demo.main()
        self.assertEqual(captured[0][:3], ('C', 10, 6))
        self.assertEqual(captured[1][:3], ('C', 30, 6))
        self.assertFalse(captured[2][3])
        self.assertEqual(captured[3][2], 7)
        self.assertEqual(captured[4][2], 6)
        self.assertEqual(captured[5][:3], ('C', 30, 6))
        self.assertEqual(len(captured), 7)

    def test_body_moves_rotates_and_keeps_roots_attached(self):
        world = World(10)
        start = world.body.position.copy()
        for step in range(60):
            world.step(DT, (650, 350), (1000, 0), 3000)
        self.assertGreater(world.body.position.x, start.x)
        self.assertGreater(world.body.angle, 0)
        for tentacle in world.tentacles:
            expected = world.body.anchor_at(tentacle.local_angle)
            self.assertLess((tentacle.nodes[0].position - expected).length(), 0.000001)

    def test_distance_solver_preserves_fixed_root(self):
        chain = Tentacle((100, 100), 0, node_count=2)
        chain.nodes[1].position = pygame.Vector2(150, 100)
        chain.satisfy_distance()
        self.assertEqual(chain.nodes[0].position, pygame.Vector2(100, 100))
        distance = (chain.nodes[1].position - chain.nodes[0].position).length()
        self.assertAlmostEqual(distance, chain.segment_length)

    def test_verlet_preserves_inertia_and_applies_gravity(self):
        chain = Tentacle((100, 100), 0, node_count=2)
        node = chain.nodes[1]
        node.previous_position = node.position - pygame.Vector2(2, 0)
        old = node.position.copy()
        chain.integrate_verlet(DT)
        self.assertAlmostEqual(node.position.x - old.x, 1.96)
        self.assertAlmostEqual(node.position.y - old.y, 180 * DT * DT)
        self.assertEqual(node.previous_position, old)
        self.assertEqual(chain.nodes[0].position, pygame.Vector2(100, 100))

    def test_bend_constraints_reduce_sharp_turn_with_iterations(self):
        chain = Tentacle((100, 100), 0, node_count=3)
        chain.nodes[2].position = pygame.Vector2(118, 82)
        chain.satisfy_bend()
        first = chain.nodes[1].position - chain.nodes[0].position
        second = chain.nodes[2].position - chain.nodes[1].position
        self.assertLess(abs(first.angle_to(second)), 90)
        for repeat in range(100):
            chain.satisfy_distance()
            chain.satisfy_bend()
        first = chain.nodes[1].position - chain.nodes[0].position
        second = chain.nodes[2].position - chain.nodes[1].position
        self.assertLessEqual(abs(first.angle_to(second)), MAX_BEND + 0.01)

    def test_circle_projection_handles_exact_center(self):
        chain = Tentacle((100, 100), 0, node_count=2)
        center = pygame.Vector2(200, 200)
        chain.nodes[1].position = center.copy()
        chain.resolve_circle_collision(center, 40)
        distance = (chain.nodes[1].position - center).length()
        self.assertAlmostEqual(distance, 40 + NODE_RADIUS)

    def test_target_guidance_reduces_tip_distance(self):
        chain = Tentacle((100, 100), 0)
        target = pygame.Vector2(350, 150)
        before = (chain.nodes[-1].position - target).length()
        chain.guide_tip_to_target(target)
        after = (chain.nodes[-1].position - target).length()
        self.assertLess(after, before)

    def test_guidance_improves_whole_chain_target_error(self):
        target = pygame.Vector2(580, 390)
        worlds = [World(10, 'B', 6), World(10, 'C', 6)]
        errors = []
        for world in worlds:
            for step in range(360):
                world.step(DT, target)
            total = 0
            for index in range(len(world.tentacles)):
                goal = world.target_for(index, target)
                total += (world.tentacles[index].nodes[-1].position - goal).length()
            errors.append(total / len(world.tentacles))
        self.assertLess(errors[1], errors[0] * 0.8)

    def test_contact_scene_and_collision_mode(self):
        worlds = [World(10, 'C', 6), World(10, 'D', 6)]
        penetrated_c = False
        for step in range(300):
            for world in worlds:
                world.step(DT, (630, 430))
                for chain in world.tentacles:
                    for node in chain.nodes:
                        self.assertTrue(math.isfinite(node.position.x))
                        self.assertTrue(math.isfinite(node.position.y))
                        distance = (node.position - world.obstacle_center).length()
                        if world.mode == 'C' and distance < world.obstacle_radius + NODE_RADIUS - 0.001:
                            penetrated_c = True
                        if world.mode == 'D' and not node.pinned:
                            self.assertGreaterEqual(distance, world.obstacle_radius + NODE_RADIUS - 0.000001)
        self.assertTrue(penetrated_c)


class FabrikBehaviorTests(unittest.TestCase):
    def assert_chain_lengths(self, chain):
        for index in range(len(chain.nodes) - 1):
            first = chain.nodes[index].position
            second = chain.nodes[index + 1].position
            self.assertAlmostEqual((second - first).length(), chain.segment_length, places=6)

    def assert_finite_chain(self, chain):
        for node in chain.nodes:
            self.assertTrue(math.isfinite(node.position.x))
            self.assertTrue(math.isfinite(node.position.y))

    def test_fabrik_reaches_target_and_preserves_root_and_lengths(self):
        chain = Tentacle((100, 100), 0)
        target = pygame.Vector2(230, 165)
        root = chain.nodes[0].position.copy()
        chain.solve_fabrik(target, iterations=100)
        self.assertLessEqual((chain.nodes[-1].position - target).length(), 0.1)
        self.assertEqual(chain.nodes[0].position, root)
        self.assert_chain_lengths(chain)
        self.assert_finite_chain(chain)
        for node in chain.nodes:
            self.assertEqual(node.previous_position, node.position)

    def test_fabrik_unreachable_target_extends_without_stretching(self):
        chain = Tentacle((100, 100), 0)
        root = chain.nodes[0].position.copy()
        target = root + pygame.Vector2(300, 120)
        direction = (target - root).normalize()
        reach = chain.segment_length * (len(chain.nodes) - 1)
        chain.solve_fabrik(target, iterations=100)
        self.assertEqual(chain.nodes[0].position, root)
        self.assertLess((chain.nodes[-1].position - (root + direction * reach)).length(), 0.000001)
        self.assertAlmostEqual((chain.nodes[-1].position - target).length(),
                               (target - root).length() - reach, places=6)
        self.assert_chain_lengths(chain)

    def test_fabrik_handles_collinear_target_inside_chain(self):
        chain = Tentacle((100, 100), 0)
        target = pygame.Vector2(150, 100)
        chain.solve_fabrik(target, iterations=100)
        self.assertLessEqual((chain.nodes[-1].position - target).length(), 0.1)
        self.assertEqual(chain.nodes[0].position, pygame.Vector2(100, 100))
        self.assert_chain_lengths(chain)
        self.assert_finite_chain(chain)

    def test_fabrik_handles_target_at_root(self):
        chain = Tentacle((100, 100), 0)
        target = chain.nodes[0].position.copy()
        chain.solve_fabrik(target, iterations=100)
        self.assertLessEqual((chain.nodes[-1].position - target).length(), 0.1)
        self.assertEqual(chain.nodes[0].position, target)
        self.assert_chain_lengths(chain)
        self.assert_finite_chain(chain)

    def test_fabrik_keeps_roots_attached_to_moving_body(self):
        world = World(10, 'I', 12)
        for step in range(60):
            world.step(DT, (580, 390), (1000, 200), 3000)
            for chain in world.tentacles:
                expected = world.body.anchor_at(chain.local_angle)
                self.assertLess((chain.nodes[0].position - expected).length(), 0.000001)
                self.assert_chain_lengths(chain)
                self.assert_finite_chain(chain)

    def test_fabrik_bypasses_dynamic_bend_and_collision_steps(self):
        world = World(1, 'I', 100)
        chain = world.tentacles[0]
        target = world.obstacle_center - pygame.Vector2(28, 0)
        with patch.object(chain, 'integrate_verlet') as verlet:
            with patch.object(chain, 'satisfy_bend') as bend:
                with patch.object(chain, 'resolve_circle_collision') as collision:
                    world.step(DT, target)
        verlet.assert_not_called()
        bend.assert_not_called()
        collision.assert_not_called()
        self.assertLessEqual((chain.nodes[-1].position - world.obstacle_center).length(), 0.1)
        self.assert_chain_lengths(chain)

    def test_main_selects_fabrik_mode(self):
        events = [[pygame.event.Event(pygame.KEYDOWN, key=pygame.K_i)],
                  [pygame.event.Event(pygame.QUIT)]]
        captured = []

        def capture(screen, world, target, show_nodes, font, small_font, fps, physics_ms):
            captured.append(world.mode)

        with patch.dict(os.environ, {'SDL_VIDEODRIVER': 'dummy'}):
            with patch('tentacle_demo.pygame.event.get', side_effect=events):
                with patch('tentacle_demo.pygame.mouse.get_pos', return_value=(580, 390)):
                    with patch('tentacle_demo.draw_world', side_effect=capture):
                        tentacle_demo.main()
        self.assertEqual(captured, ['I', 'I'])


if __name__ == '__main__':
    unittest.main()
