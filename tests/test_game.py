import unittest
from counterstrike.game import Game, Actor, GRID, SITES, T_SPAWNS, CT_SPAWNS, can_move, pathfind, visible


class GameTests(unittest.TestCase):
    def test_all_spawns_reach_both_sites(self):
        for spawn in T_SPAWNS + CT_SPAWNS:
            self.assertTrue(can_move(*spawn), spawn)
            for site in SITES:
                self.assertTrue(pathfind(spawn, site), (spawn, site))

    def test_courtyard_has_open_routes_and_connected_floor(self):
        # A broad central courtyard must remain open rather than becoming a maze.
        for z in (5, 6, 13, 16):
            self.assertGreaterEqual(sum(tile == 0 for tile in GRID[z]), 20)
        for z, row in enumerate(GRID):
            for x, tile in enumerate(row):
                if tile == 0 and (x, z) != (2, 9):
                    self.assertTrue(pathfind(T_SPAWNS[0], (x + .5, z + .5)), (x, z))

    def test_first_round_has_equal_bot_equipment(self):
        game = Game(4)
        self.assertTrue(all(actor.weapon == 'pistol' for actor in game.actors))

    def test_paths_do_not_cross_walls(self):
        route = pathfind(T_SPAWNS[0], SITES[0])
        self.assertTrue(route)
        self.assertTrue(all(GRID[int(z)][int(x)] == 0 for x, z in route))

    def test_buy_reload_and_armor(self):
        g = Game(1)
        self.assertFalse(g.buy('rifle'))
        self.assertTrue(g.buy('armor'))
        self.assertEqual(g.player.armor, 100)
        self.assertEqual(g.money, 150)
        p = g.player; p.ammo = 2; self.assertTrue(p.reload())
        p.tick(3)
        self.assertEqual(p.ammo, 12)
        self.assertEqual(p.reserve, 38)

    def test_shoot_and_friendly_fire(self):
        g = Game(1); p = g.player
        enemy = g.actors[5]; enemy.x, enemy.z = p.x - 2, p.z
        self.assertTrue(visible(p.x,p.z,enemy.x,enemy.z))
        self.assertTrue(g.shoot(p, 3.141592653589793, -.15))
        self.assertLess(enemy.health, 100)
        friend = g.actors[1]
        g.damage(p, friend, 100)
        self.assertEqual(friend.health, 100)

    def test_defuse_and_round_reset(self):
        g=Game(1); g.bomb=(g.player.x,g.player.z); g.bomb_timer=35
        for a in g.actors[1:]: a.alive = False
        # Leave one opponent alive to satisfy the round state.
        g.actors[-1].alive = True
        for _ in range(101): g.update(.05,True)
        self.assertEqual(g.winner,'CT')
        self.assertEqual(g.score['CT'],1)
        for _ in range(102): g.update(.05)
        self.assertEqual(g.round_number,2)
        self.assertEqual(g.score['CT'],1)

    def test_attacker_plants_at_site(self):
        g = Game(3)
        g.target_site = 0
        attacker = g.actors[5]
        attacker.x, attacker.z = SITES[0]
        for actor in g.actors:
            if actor is not g.player and actor is not attacker:
                actor.alive = False
        for _ in range(61):
            g.update(.05)
        self.assertEqual(g.bomb, SITES[0])
        self.assertGreater(g.bomb_timer, 34)

    def test_walls_block_visibility(self):
        self.assertFalse(visible(12.5, 9.5, 17.5, 9.5))
        self.assertTrue(visible(12.5, 6.5, 17.5, 6.5))

    def test_bomb_ends_round_after_all_attackers_dead(self):
        g=Game(2); g.bomb=SITES[0]; g.bomb_timer=.02
        for a in g.actors:
            if a.team=='T': a.alive=False
        g.update(.05)
        self.assertEqual(g.winner,'T')

if __name__ == '__main__': unittest.main()
