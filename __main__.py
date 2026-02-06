import arcade
import math
from pathlib import Path
from typing import Protocol


SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 768
SCREEN_TITLE = "Tower Defence Demo"

TILE_SIZE = 128
TURRET_RANGE = 2 * TILE_SIZE
TURRET_DAMAGE = 25

TANK_HEALTH = 500
TANK_SPEED = 100

SPAWN_INTERVAL = 5.0


BASE_DIR = Path(__file__).parent
TANK_TEXTURE = BASE_DIR / "tank.png"
TURRET_TEXTURE = BASE_DIR / "turret.png"
SNIPER_TURRET_TEXTURE = BASE_DIR / "sniper_turret.png"
GATLING_TURRET_TEXTURE = BASE_DIR / "other_turret_i_dont_remember_how_i_named_it.png"
MAP_PATH = BASE_DIR / "map5.tmx" 
BULLET_TEXTURE = BASE_DIR / "bullet.png"
SPEED_BUTTON_TEXTURE = BASE_DIR / "speed_button.png"


class HasHealth(Protocol):
    health: float
    max_hp: float
    center_x: float
    center_y: float


class HPbar:
    def __init__(self, owner: HasHealth, width=60, height=15):
        self.owner = owner
        self.width = width
        self.height = height


    def draw(self):
        xr = self.owner.center_x
        yr = self.owner.center_y + 30

        base_rect = arcade.rect.XYWH(xr, yr, self.width, self.height)
        hp_percent = self.owner.health / self.owner.max_hp

        if hp_percent >= 0.5:
            color = (round((1 - hp_percent) * 254 * 2), 255, 0)
        else:
            color = (255, round(hp_percent * 2 * 255), 0)


        #color = (round((1 - hp_percent) * 255), round(hp_percent * 255), 0)

        hp_rect = arcade.rect.LBWH(xr - (self.width / 2), yr - (self.height / 2) + self.height * 0.05, self.width * hp_percent, self.height * 0.9)

        arcade.draw_rect_filled(base_rect, arcade.color.WHITE)
        arcade.draw_rect_filled(hp_rect, color)




class Turret(arcade.Sprite):
    def __init__(self, x, y, texture=TURRET_TEXTURE, scale=0.8):
        super().__init__(texture, scale=scale)  # FIX
        self.center_x = x
        self.center_y = y
        self.range = TURRET_RANGE
        self.target = None
        self.shoot_cooldown = 0
        self.shoot_delay = 0.5
        self.bullet_scale = 0.1
        self.turret_damage = TURRET_DAMAGE
        self.bullet_speed = 400
        self.turret_cost = 50

    def update(self, delta_time, tanks):
        if self.shoot_cooldown > 0:
            self.shoot_cooldown -= delta_time

        self.target = None
        closest_distance = self.range

        for tank in tanks:
            dx = tank.center_x - self.center_x
            dy = tank.center_y - self.center_y
            distance = math.hypot(dx, dy)

            if distance <= self.range and distance < closest_distance:
                self.target = tank
                closest_distance = distance

        if self.target:
            dx = self.target.center_x - self.center_x
            dy = self.target.center_y - self.center_y
            self.angle = -math.degrees(math.atan2(dy, dx))

            if self.shoot_cooldown <= 0:
                # self.target.take_damage(TURRET_DAMAGE)
                self.shoot_cooldown = self.shoot_delay
                #(self, x, y, target, bullet_scale, speed, damage)
                return Bullet(self.center_x, self.center_y, 
                              self.target, self.bullet_scale, 
                              self.bullet_speed, self.turret_damage
                              )
            
    
# class SniperTurret(Turret):
#     def __init__(self, x, y):
#         super().__init__(x, y, texture=SNIPER_TURRET_TEXTURE, scale=0.8)
#         self.range = TURRET_RANGE * 1.5
#         self.bullet_scale = 0.15
#         self.shoot_delay = 1
#         self.turret_damage = TURRET_DAMAGE * 2
#         self.bullet_speed = 600


class SniperTurret(Turret):
    def __init__(self, x, y):
        super().__init__(x, y, texture=SNIPER_TURRET_TEXTURE, scale=0.8)
        self.range = TURRET_RANGE * 1.5
        self.bullet_scale = 0.15
        self.shoot_delay = 1
        self.turret_damage = TURRET_DAMAGE * 2
        self.bullet_speed = 600
        self.turret_cost = 60


class GatlingTurret(Turret):
    def __init__(self, x, y):
        super().__init__(x, y, texture=GATLING_TURRET_TEXTURE, scale=0.7)
        self.range = TURRET_RANGE * 0.9
        self.bullet_scale = 0.04
        self.shoot_delay = 0.05
        self.turret_damage = TURRET_DAMAGE * 0.2
        self.bullet_speed = 1000
        self.turret_cost = 80



class Tank(arcade.Sprite):
    def __init__(self, waypoints, speed, health):
        super().__init__(TANK_TEXTURE, scale=0.15)
        self.waypoints = waypoints
        self.current_waypoint = 0
        self.health = health
        self.max_hp = health
        self.speed = speed
        

        if waypoints:
            self.center_x, self.center_y = waypoints[0]

    def take_damage(self, damage):
        self.health -= damage

    def is_dead(self):
        return self.health <= 0

    def reached_end(self):
        return self.current_waypoint >= len(self.waypoints)

    def update(self, delta_time):
        if self.current_waypoint >= len(self.waypoints):
            return

        target_x, target_y = self.waypoints[self.current_waypoint]
        dx = target_x - self.center_x
        dy = target_y - self.center_y
        distance = math.hypot(dx, dy)

        if distance == 0:
            self.current_waypoint += 1
            return

        self.angle = math.degrees(math.atan2(dy, -dx)) - 90

        if distance > 5:
            self.center_x += (dx / distance) * self.speed * delta_time
            self.center_y += (dy / distance) * self.speed * delta_time
        else:
            self.current_waypoint += 1


class Bullet(arcade.Sprite):
    def __init__(self, x, y, target, bullet_scale, speed, damage):
        super().__init__(BULLET_TEXTURE, scale=bullet_scale)
        self.center_x = x
        self.center_y = y
        self.target = target
        self.speed = speed
        self.damage = damage

    def update(self, delta_time):
        if not self.target or self.target.is_dead():
            self.remove_from_sprite_lists()
            return
        
        dx = self.target.center_x - self.center_x
        dy = self.target.center_y - self.center_y

        distance = math.hypot(dx, dy)

        if distance <= 10:
            self.target.take_damage(self.damage)
            self.remove_from_sprite_lists()
            return
        
        self.center_x += (dx / distance) * self.speed * delta_time
        self.center_y += (dy / distance) * self.speed * delta_time





class TowerDefenceGame(arcade.Window):
    def __init__(self):
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)
        arcade.set_background_color(arcade.color.DARK_GREEN)

        self.turret_list = arcade.SpriteList()
        self.tank_list = arcade.SpriteList()
        self.bullet_list = arcade.SpriteList()
        self.hp_bar_list = []
        self.money = 150
        self.money_for_death = 20 #получаемые деньги за убийство
        self.turret_cost = 50 #стоимость турели
        self.lives = 1
        self.wave = 1
        self.tile_map = None
        self.spawn_timer = SPAWN_INTERVAL
        

        self.timer_between_waves = 3
        self.num_of_enem = 5


        self.waypoints = []
        self.tank_speed = TANK_SPEED
        self.tank_health = TANK_HEALTH
        self.buildable_tiles = []

        self.spawn_interval = SPAWN_INTERVAL

        self.turret_range_visibility = True
        self.occupied_tiles = set()

        self.current_turret = Turret
        self.current_turret_dict = {Turret: 'Обычная', SniperTurret: 'Снайперка', GatlingTurret: 'Пулемет'}


        self.game_state = "game"

        self.time_scale = 1.0
        self.speed_button = arcade.Sprite(SPEED_BUTTON_TEXTURE, scale=0.2)
        self.speed_button.center_x = SCREEN_WIDTH - self.speed_button.width // 2
        self.speed_button.center_y = SCREEN_HEIGHT - self.speed_button.height // 2

        self.text_money = arcade.Text(f"Money: {self.money}", 30, 730, arcade.color.YELLOW, 20)
        self.text_lives = arcade.Text(f"Lives: {self.lives}", 30, 700, arcade.color.DARK_CANDY_APPLE_RED, 20)
        self.text_waves = arcade.Text(f"Wave №{self.wave}", 30, 670, arcade.color.DARK_BLUE_GRAY, 20)
        self.text_enem_left = arcade.Text(f"Enemies left: {int(self.num_of_enem + len(self.tank_list))}", 30, 640, arcade.color.BLACK, 20)
        self.text_current_turret = arcade.Text(f"Выбранная турелька: {self.current_turret_dict[self.current_turret]}", 920, 60, arcade.color.BLACK, 20)
        self.text_turret_cost = arcade.Text(f"Цена: {self.current_turret(0, 0).turret_cost}", 920, 30, arcade.color.BLACK, 20)

        self.text_fail = arcade.Text(f"YOU FAILED!!!!! Press F to restart", 200, SCREEN_HEIGHT // 2, arcade.color.RED, 50)
        self.text_victory = arcade.Text(f"YOU WON!!!!!:D Press SPACE to restart", 0, SCREEN_HEIGHT // 2, arcade.color.GREEN_YELLOW, 60)


    def setup(self):
        self.tile_map = arcade.load_tilemap(MAP_PATH, scaling=0.5)

        # waypoints (FIX)
        objs = self.tile_map.object_lists.get("waypoints", [])
        objs = sorted(objs, key=lambda o: int(o.name))
        self.waypoints = [tuple(o.shape) for o in objs]

        # buildable tiles
        for sprite in self.tile_map.sprite_lists.get("buildable", []):
            self.buildable_tiles.append((sprite.center_x, sprite.center_y))

    def on_draw(self):
        self.clear()

        for layer in ("ground", "path", "buildable"):
            if layer in self.tile_map.sprite_lists:
                self.tile_map.sprite_lists[layer].draw()

        self.bullet_list.draw()
        self.turret_list.draw()
        self.tank_list.draw()

        if self.turret_range_visibility:
            turret_radius_color = arcade.color.LIGHT_BLUE
        else:
            turret_radius_color = (0, 0, 0, 0)

        for turret in self.turret_list:
            arcade.draw_circle_outline(
                turret.center_x, turret.center_y,
                turret.range, turret_radius_color, 2
            )

            
        for tank in self.tank_list:
            if tank.health != tank.max_hp:
                hpbar = HPbar(tank)
                hpbar.draw()

        arcade.draw_lbwh_rectangle_filled(20, 615, 190, 250, (255, 255, 255, 80))
        self.text_money.draw()
        self.text_lives.draw()
        self.text_waves.draw()
        self.text_enem_left.draw()
        self.text_current_turret.draw()
        self.text_turret_cost.draw()

        if self.time_scale > 1 and self.game_state == "game":
            arcade.draw_sprite(self.speed_button)

        if self.game_state != "game":
            arcade.draw_lbwh_rectangle_filled(0, 0, SCREEN_WIDTH, SCREEN_HEIGHT, (0, 0, 0, 50))

        if self.game_state == "fail":
            self.text_fail.draw()

        if self.game_state == "victory":
            self.text_victory.draw()

    def on_update(self, delta_time):

        # БЛОК ИГРЫ
        
        if self.game_state == "game":

            scaled_delta_time = delta_time * self.time_scale

            for turret in self.turret_list:
                bullet = turret.update(scaled_delta_time, self.tank_list)
                if bullet:
                    self.bullet_list.append(bullet)
                
            self.bullet_list.update(scaled_delta_time)
            self.tank_list.update(scaled_delta_time)

            for tank in self.tank_list:
                if tank.is_dead():
                    tank.remove_from_sprite_lists()
                    self.money += self.money_for_death

                elif tank.reached_end():
                    tank.remove_from_sprite_lists()
                    self.lives -= 1

            self.spawn_timer -= scaled_delta_time
            if self.spawn_timer <= 0 and self.waypoints and self.num_of_enem > 0:
                self.tank_list.append(Tank(self.waypoints, self.tank_speed, self.tank_health))
                self.num_of_enem -= 1
                self.spawn_timer = self.spawn_interval

            if self.num_of_enem == 0 and len(self.tank_list) == 0:
                self.wave += 1
                self.num_of_enem = int((5 + (self.wave-1) * 1.5) // 1)
                self.tank_speed *= 1.1
                self.tank_health *= 1.4
                self.spawn_interval *= 0.9

            # exit game / game over / kill run
            if self.lives <= 0:
                print("Game Over!")
                self.game_state = "fail"
                return
            
            elif self.wave > 9:
                self.game_state = "victory"
                return


            self.text_money.text = f"Money: {self.money}"
            self.text_lives.text = f"Lives: {self.lives}"
            self.text_waves.text = f"Wave №{self.wave}"
            self.text_enem_left.text = f"Enemies left: {int(self.num_of_enem + len(self.tank_list))}"
            self.text_current_turret.text = f"Выбранная турелька: {self.current_turret_dict[self.current_turret]}"
            self.text_turret_cost.text = f"Цена: {self.current_turret(0, 0).turret_cost}"

        # БЛОК МЕНЮ(будет... или не будет........)





    def on_mouse_press(self, x, y, button, modifiers):

        if button == arcade.MOUSE_BUTTON_LEFT:
            for tx, ty in self.buildable_tiles:

                turret_class = self.current_turret
                cost = turret_class(0, 0).turret_cost

                if (math.hypot(x - tx, y - ty) < TILE_SIZE / 2) and (self.money >= cost) and self.game_state == "game":
                    tile_pos = (tx, ty)

                    if tile_pos in self.occupied_tiles:
                        return
                    
                    self.turret_list.append(turret_class(tx, ty))
                    self.occupied_tiles.add(tile_pos)

                    self.money -= cost
                    return
                
        elif button == arcade.MOUSE_BUTTON_RIGHT:
            touched_turrets = arcade.get_sprites_at_point((x, y), self.turret_list)

            for turret in touched_turrets:
                self.turret_list.remove(turret)
                self.occupied_tiles.remove((turret.center_x, turret.center_y))
                self.money += round(turret.turret_cost * 0.6)
        else:
            return
        
    def on_key_press(self, key, modifiers):
        if key == arcade.key.SPACE and self.game_state != "victory":
            self.time_scale = 3.0

        elif key == arcade.key.R and modifiers & arcade.key.MOD_CTRL:
            self.turret_range_visibility = not self.turret_range_visibility

        elif key == arcade.key.Z and modifiers & arcade.key.MOD_CTRL:
            self.current_turret = Turret

        elif key == arcade.key.X and modifiers & arcade.key.MOD_CTRL:
            self.current_turret = SniperTurret

        elif key == arcade.key.C and modifiers & arcade.key.MOD_CTRL:
            self.current_turret = GatlingTurret                    

        elif key == arcade.key.ESCAPE and self.game_state != 'fail':
            if self.game_state == "game":
                self.game_state = "pause"
            else:
                self.game_state = "game"

        elif (key == arcade.key.F and self.game_state == "fail") or (key == arcade.key.SPACE and self.game_state == "victory"):
            self.game_state = "game"
            self.tank_list.clear()
            self.bullet_list.clear()
            self.hp_bar_list.clear()
            self.turret_list.clear()
            self.lives = 5
            self.money = 150
            self.wave = 1
            self.num_of_enem = 5

        
    
    def on_key_release(self, key, modifiers):
        if key == arcade.key.SPACE:
            self.time_scale = 1.0  




def main():
    game = TowerDefenceGame()
    game.setup()
    arcade.run()


if __name__ == "__main__":
    main()

