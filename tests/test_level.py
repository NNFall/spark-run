import unittest

from level import BATTERIES, BEACON, ROUND_TIME, Level


FPS = 60


class LevelTests(unittest.TestCase):
    def setUp(self):
        self.level = Level()

    def go(self, target, jump=False, drop=False):
        """Дойти до координаты и дождаться приземления, используя только стрелки."""
        player = self.level.player
        for frame in range(2 * FPS):
            distance = target - player.x
            if self.level.result or (frame and abs(distance) < 1 and player.grounded):
                return
            direction = 0 if abs(distance) < 1 else (1 if distance > 0 else -1)
            self.level.step(1 / FPS, direction, jump and frame == 0, drop and frame == 0)
        self.fail(f"Робот не дошёл до x={target}")

    def climb_left(self):
        self.go(90)
        self.go(40, jump=True)
        self.go(16, jump=True)
        self.go(78, jump=True)
        self.go(140)

    def test_battery_scores_only_once(self):
        self.go(90)
        self.assertEqual(self.level.score, 100)
        self.go(40, jump=True)
        self.go(90, drop=True)
        self.assertEqual(self.level.score, 200)

    def test_beacon_needs_all_batteries(self):
        self.climb_left()
        self.go(192, jump=True)
        self.go(250)
        self.go(BEACON[0], jump=True)
        self.assertTrue(self.level.at_beacon)
        self.assertTrue(self.level.batteries)
        self.assertIsNone(self.level.result)

    def test_round_can_be_won_using_arrows(self):
        self.climb_left()
        self.go(200, drop=True)
        self.go(302, jump=True)
        self.go(339, drop=True)
        self.go(302, jump=True)
        self.go(249, jump=True)
        self.go(192, jump=True)
        self.assertFalse(self.level.batteries)
        self.assertEqual(self.level.score, 100 * len(BATTERIES))
        self.assertIsNone(self.level.result)
        self.go(250)
        self.go(BEACON[0], jump=True)
        self.assertEqual(self.level.result, "win")
        self.assertGreater(self.level.score, 100 * len(BATTERIES))

    def test_drones_can_end_round(self):
        self.go(200)
        for _ in range(20 * FPS):
            self.level.step(1 / FPS, 0)
        self.assertEqual(self.level.player.lives, 0)
        self.assertEqual(self.level.result, "hit")

    def test_time_runs_out_at_start_position(self):
        for _ in range(ROUND_TIME * FPS - 1):
            self.level.step(1 / FPS, 0)
        self.assertIsNone(self.level.result)
        self.assertEqual(self.level.seconds_left, 1)
        self.level.step(1 / FPS, 0)
        self.assertEqual(self.level.result, "timeout")
        self.assertEqual(self.level.score, 0)


if __name__ == "__main__":
    unittest.main()
