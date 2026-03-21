import pygame
import sys
import os
import math
import random
import argparse

# ---------- ФУНКЦИИ ДЛЯ КОРРЕКТНОЙ РАБОТЫ В EXE ----------
def get_base_path():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

def get_resource_path(relative_path):
    if getattr(sys, 'frozen', False):
        base_path = sys._MEIPASS
    else:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

class Player:
    def __init__(self, x, y, hitbox_size=(10, 10)):
        self.x = x
        self.y = y
        self.hitbox = pygame.Rect(0, 0, hitbox_size[0], hitbox_size[1])
        self.update_hitbox()

        self.gun_width = 80
        self.gun_height = 22
        gun_path = get_resource_path(os.path.join("source", "image", "final_boss", "gun", "gun.png"))
        gun_image_original = pygame.image.load(gun_path).convert_alpha()
        self.gun_image = pygame.transform.scale(gun_image_original, (self.gun_width, self.gun_height))
        self.gun_rect = self.gun_image.get_rect()
        self.gun_offset = (0, 0)

    def update_hitbox(self):
        self.hitbox.center = (self.x + 4, self.y + 5)

    def update(self, pos):
        self.x, self.y = pos
        self.update_hitbox()
        self.gun_rect.center = (self.hitbox.centerx + self.gun_offset[0],
                                self.hitbox.centery + self.gun_offset[1])

    def draw_debug(self, screen):
        s = pygame.Surface(self.hitbox.size, pygame.SRCALPHA)
        s.fill((255, 0, 0, 80))
        screen.blit(s, self.hitbox.topleft)
        pygame.draw.rect(screen, (255, 0, 0), self.hitbox, 2)

    def draw_gun(self, screen, target_pos):
        dx = target_pos[0] - self.gun_rect.centerx
        dy = target_pos[1] - self.gun_rect.centery
        angle = math.degrees(math.atan2(-dy, dx))

        screen_width = screen.get_width()
        if self.gun_rect.centerx > screen_width // 2:
            gun_img = pygame.transform.flip(self.gun_image, True, False)
            angle = angle + 180
        else:
            gun_img = self.gun_image

        rotated_image = pygame.transform.rotate(gun_img, angle)
        rotated_rect = rotated_image.get_rect(center=self.gun_rect.center)
        screen.blit(rotated_image, rotated_rect)


class Bullet:
    def __init__(self, x, y, angle, speed=15, damage=10):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = speed
        self.damage = damage
        self.radius = 3
        self.active = True

    def update(self):
        self.x += math.cos(self.angle) * self.speed
        self.y -= math.sin(self.angle) * self.speed
        screen = pygame.display.get_surface()
        if self.x < -100 or self.x > screen.get_width() + 100 or \
           self.y < -100 or self.y > screen.get_height() + 100:
            self.active = False

    def draw(self, screen):
        if self.active:
            pygame.draw.circle(screen, (255, 200, 0), (int(self.x), int(self.y)), self.radius)


class Shell:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(2, 5)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.gravity = 0.3
        self.size = (10, 15)
        sleeve_path = get_resource_path(os.path.join("source", "image", "final_boss", "gun", "sleeve.png"))
        self.image = pygame.image.load(sleeve_path).convert_alpha()
        self.image = pygame.transform.scale(self.image, self.size)
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.active = True

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += self.gravity
        self.rect.center = (self.x, self.y)
        screen = pygame.display.get_surface()
        if self.y > screen.get_height() + 100 or self.x < -100 or self.x > screen.get_width() + 100:
            self.active = False

    def draw(self, screen):
        if self.active:
            screen.blit(self.image, self.rect)


class Axe:
    def __init__(self, screen_w, screen_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.side = random.choice(["left", "right"])
        self.y = random.randint(screen_h // 3, screen_h - 100)
        self.speed = 12
        if self.side == "left":
            self.x = -200
            self.vx = self.speed
        else:
            self.x = screen_w + 200
            self.vx = -self.speed
        path = get_resource_path(os.path.join("source", "image", "final_boss", "boss_attack", "axe.png"))
        self.image_original = pygame.image.load(path).convert_alpha()
        self.image_original = pygame.transform.scale(self.image_original, (250, 100))
        if self.side == "right":
            self.image_original = pygame.transform.flip(self.image_original, True, False)
        self.angle = 0
        self.rotation_speed = random.choice([-15, -10, 10, 15])
        self.image = self.image_original
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.active = True

    def update(self):
        self.x += self.vx
        self.angle += self.rotation_speed
        self.image = pygame.transform.rotate(self.image_original, self.angle)
        self.rect = self.image.get_rect(center=(self.x, self.y))
        if self.side == "left" and self.x > self.screen_w + 200:
            self.active = False
        elif self.side == "right" and self.x < -200:
            self.active = False

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class Bomb:
    def __init__(self, x, y, screen_h):
        self.x = x
        self.y = y
        self.speed = 10
        self.screen_h = screen_h
        self.active = True
        self.radius = 20
        path = get_resource_path(os.path.join("source", "image", "final_boss", "boss_attack", "bomb.png"))
        orig = pygame.image.load(path).convert_alpha()
        self.image = pygame.transform.rotate(orig, -90)
        self.image = pygame.transform.scale(self.image, (100, 150))
        self.rect = self.image.get_rect(center=(self.x, self.y))

    def update(self):
        self.y += self.speed
        self.rect.center = (self.x, self.y)
        if self.y + self.rect.height//2 > self.screen_h:
            self.active = False
            return True
        return False

    def draw(self, screen):
        if self.active:
            screen.blit(self.image, self.rect)

    def get_rect(self):
        return self.rect


class Explosion:
    def __init__(self, x, y, player):
        self.x = x
        self.y = y
        self.lifetime = 15
        self.age = 0
        self.damage_dealt = False
        self.damage = 20
        self.radius = 300
        self.player = player
        path = get_resource_path(os.path.join("source", "image", "final_boss", "boss_attack", "explosion.png"))
        self.image = pygame.image.load(path).convert_alpha()
        self.image = pygame.transform.scale(self.image, (600, 600))
        self.rect = self.image.get_rect(center=(self.x, self.y-100))

        if not self.damage_dealt and self.player is not None:
            dist = math.hypot(self.player.hitbox.centerx - self.x,
                              self.player.hitbox.centery - self.y)
            if dist < self.radius:
                pass

    def update(self):
        self.age += 1
        return self.age < self.lifetime

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class MachineGun:
    def __init__(self, screen_w, screen_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.y = screen_h-60
        self.speed = 5
        self.shoot_timer = 0
        self.shoot_delay = 6

        self.x = -100
        self.vx = self.speed

        path = get_resource_path(os.path.join("source", "image", "final_boss", "boss_attack", "gun.png"))
        orig = pygame.image.load(path).convert_alpha()
        self.image = pygame.transform.rotate(orig, 90)
        self.image = pygame.transform.scale(self.image, (80, 150))
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.active = True

    def update(self):
        self.x += self.vx
        if self.x > self.screen_w + 200:
            self.x = -200
        elif self.x < -200:
            self.x = self.screen_w + 200
        self.rect.center = (self.x, self.y)

    def shoot(self):
        return MachineGunBullet(self.x, self.y)

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class MachineGunBullet:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 8
        self.radius = 4
        self.damage = 5
        self.active = True

    def update(self):
        self.y -= self.speed
        if self.y < -100:
            self.active = False

    def draw(self, screen):
        if self.active:
            pygame.draw.circle(screen, (255, 100, 100), (int(self.x), int(self.y)), self.radius)


class MachineGunTop:
    def __init__(self, screen_w, screen_h):
        self.screen_w = screen_w
        self.screen_h = screen_h
        self.y = 60
        self.speed = 5
        self.shoot_timer = 0
        self.shoot_delay = 6

        self.x = -100
        self.vx = self.speed

        path = get_resource_path(os.path.join("source", "image", "final_boss", "boss_attack", "gun.png"))
        orig = pygame.image.load(path).convert_alpha()
        self.image = pygame.transform.rotate(orig, -90)
        self.image = pygame.transform.scale(self.image, (80, 150))
        self.rect = self.image.get_rect(center=(self.x, self.y))
        self.active = True

    def update(self):
        self.x += self.vx
        if self.x > self.screen_w + 200:
            self.x = -200
        elif self.x < -200:
            self.x = self.screen_w + 200
        self.rect.center = (self.x, self.y)

    def shoot(self):
        return MachineGunBulletDown(self.x, self.y)

    def draw(self, screen):
        screen.blit(self.image, self.rect)


class MachineGunBulletDown:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.speed = 8
        self.radius = 4
        self.damage = 5
        self.active = True

    def update(self):
        self.y += self.speed
        if self.y > pygame.display.get_surface().get_height() + 100:
            self.active = False

    def draw(self, screen):
        if self.active:
            pygame.draw.circle(screen, (255, 100, 100), (int(self.x), int(self.y)), self.radius)


class MAX_boss:
    def __init__(self, x, y):
        self.target_x = x
        self.target_y = y
        self.size = 500
        self.amplitude = 100
        self.start_offset = -800
        self.current_y_offset = self.start_offset
        self.descent_speed = 5
        self.t = 0
        self.speed = 0.03
        self.is_descending = True
        self.transition_distance = 150

        self.max_health = 1000
        self.health = self.max_health

        self.speed_acceleration = 0.005
        self.is_accelerating = False

        self.image_path = get_resource_path(os.path.join("source", "image", "max", "scam.png"))
        self.image_load = pygame.image.load(self.image_path)
        self.image = pygame.transform.scale(self.image_load, (self.size, self.size))
        self.x, self.y = self.get_trajectory_position(self.t, self.current_y_offset)

    def get_trajectory_position(self, t, y_offset):
        a = self.amplitude
        denominator = 1 + math.sin(t)**2
        offset_x = a * math.cos(t) / denominator
        offset_y = a * math.sin(t) * math.cos(t) / denominator

        center_x = self.target_x + self.size//2 + offset_x
        center_y = self.target_y + self.size//2 + offset_y + y_offset
        return (center_x - self.size//2, center_y - self.size//2)

    def update(self):
        if self.is_descending:
            distance_to_target = abs(self.current_y_offset)
            if distance_to_target <= self.transition_distance:
                speed_factor = distance_to_target / self.transition_distance
                current_speed = self.descent_speed * max(0.3, speed_factor)
            else:
                current_speed = self.descent_speed
            self.current_y_offset += current_speed
            if self.current_y_offset >= 0:
                self.current_y_offset = 0
                self.is_descending = False
            self.t += self.speed
            self.x, self.y = self.get_trajectory_position(self.t, self.current_y_offset)
        else:
            self.t += self.speed
            if self.is_accelerating:
                self.speed += self.speed_acceleration
            self.x, self.y = self.get_trajectory_position(self.t, 0)

    def draw(self, screen):
        screen.blit(self.image, (self.x, self.y))

    def draw_trajectory(self, screen):
        points = []
        if self.is_descending:
            for i in range(0, 360):
                t = i * 0.02
                x, y = self.get_trajectory_position(t, self.current_y_offset)
                points.append((x + self.size//2, y + self.size//2))
        else:
            for i in range(0, 360):
                t = i * 0.02
                x, y = self.get_trajectory_position(t, 0)
                points.append((x + self.size//2, y + self.size//2))
        if len(points) > 1:
            pygame.draw.lines(screen, (100, 100, 100), False, points, 2)

    def take_damage(self, amount):
        self.health -= amount
        if self.health < 0:
            self.health = 0

    def is_alive(self):
        return self.health > 0

    def start_accelerating(self):
        self.is_accelerating = True


def run_boss_game(ending_type='neutral'):
    """Запускает игру с боссом. Возвращает 0 при победе, 1 при поражении."""
    pygame.init()
    pygame.mixer.init()

    screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
    pygame.display.set_caption("MAX - Битва с боссом")
    screen_w = screen.get_width()
    screen_h = screen.get_height()
    clock = pygame.time.Clock()

    player = Player(screen_w // 2, screen_h // 2, hitbox_size=(10, 15))
    Max = MAX_boss(screen_w//2-250, screen_h//2-500)

    # Загружаем звуки
    sound_dir = get_resource_path(os.path.join("source", "sound"))
    music_path = os.path.join(sound_dir, "b1.mp3")
    try:
        pygame.mixer.music.load(music_path)
        pygame.mixer.music.play(loops=-1)
    except:
        pass

    try:
        shot_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b3.mp3"))
        hit_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b2.mp3"))
        bomb_fall_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b8.mp3"))
        explosion_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b5.mp3"))
        axe_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b7.mp3"))
        machine_gun_sound = pygame.mixer.Sound(os.path.join(sound_dir, "b4.mp3"))
        
        shot_sound.set_volume(0.7)
        hit_sound.set_volume(0.7)
        bomb_fall_sound.set_volume(0.7)
        explosion_sound.set_volume(0.7)
        axe_sound.set_volume(0.7)
        machine_gun_sound.set_volume(0.4)
    except:
        class DummySound:
            def play(self): pass
            def set_volume(self, v): pass
        shot_sound = hit_sound = bomb_fall_sound = explosion_sound = axe_sound = machine_gun_sound = DummySound()

    debug = False
    run = True

    # Параметры стрельбы и перезарядки
    bullets = []
    shells = []
    axes = []
    bombs = []
    explosions = []
    machine_guns = []
    machine_gun_bullets = []
    machine_gun_spawned = False
    machine_guns_top = []
    machine_gun_bullets_down = []
    machine_gun_top_spawned = False

    PELLETS_COUNT = 8
    SPREAD_ANGLE = 0.3
    RELOAD_DURATION = 5000
    last_shot_time = 0

    ATTACK_DELAY_BASE = 180
    BOMB_DELAY_BASE = 120
    MG_SHOOT_DELAY_BASE = 6

    attack_delay = ATTACK_DELAY_BASE
    bomb_delay = BOMB_DELAY_BASE
    mg_shoot_delay = MG_SHOOT_DELAY_BASE

    attack_timer = 0
    bomb_timer = 0

    axe_sound_timer = 0
    AXE_SOUND_INTERVAL = 60

    player_health = 200
    player_max_health = 200

    death_animation = False
    death_start_time = 0
    DEATH_DURATION = 5000
    white_surface = pygame.Surface((screen_w, screen_h))
    white_surface.fill((255, 255, 255))
    white_surface.set_alpha(0)

    HEALTH_BAR_WIDTH = screen_w - 100
    HEALTH_BAR_HEIGHT = 30
    HEALTH_BAR_X = 50
    HEALTH_BAR_Y = 20
    HEALTH_BAR_BG_COLOR = (60, 60, 60)
    HEALTH_BAR_FG_COLOR = (255, 0, 0)

    PLAYER_HEALTH_BAR_WIDTH = 300
    PLAYER_HEALTH_BAR_HEIGHT = 20
    PLAYER_HEALTH_BAR_X = 20
    PLAYER_HEALTH_BAR_Y = screen_h - 40
    PLAYER_HEALTH_BG_COLOR = (60, 60, 60)
    PLAYER_HEALTH_FG_COLOR = (0, 200, 0)

    FONT = pygame.font.Font(None, 24)

    def damage_player(amount):
        nonlocal player_health
        player_health -= amount
        if player_health < 0:
            player_health = 0
        hit_sound.play()

    game_outcome = None

    while run:
        current_time = pygame.time.get_ticks()

        if Max.health <= 300:
            attack_delay = int(ATTACK_DELAY_BASE / 2)
            bomb_delay = int(BOMB_DELAY_BASE / 2)
            mg_shoot_delay = int(MG_SHOOT_DELAY_BASE / 2)
        elif Max.health <= 600:
            attack_delay = int(ATTACK_DELAY_BASE / 1.5)
            bomb_delay = int(BOMB_DELAY_BASE / 1.5)
            mg_shoot_delay = int(MG_SHOOT_DELAY_BASE / 1.5)
        else:
            attack_delay = ATTACK_DELAY_BASE
            bomb_delay = BOMB_DELAY_BASE
            mg_shoot_delay = MG_SHOOT_DELAY_BASE

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                run = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                run = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_h:
                debug = not debug
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if Max.is_alive() and not death_animation and current_time - last_shot_time >= RELOAD_DURATION and player_health > 0:
                    gun_center = player.gun_rect.center
                    boss_center = (Max.x + Max.size//2, Max.y + Max.size//2)
                    dx = boss_center[0] - gun_center[0]
                    dy = boss_center[1] - gun_center[1]
                    base_angle = math.atan2(-dy, dx)
                    for _ in range(PELLETS_COUNT):
                        spread = random.uniform(-SPREAD_ANGLE, SPREAD_ANGLE)
                        angle = base_angle + spread
                        bullet = Bullet(gun_center[0], gun_center[1], angle, speed=12, damage=5)
                        bullets.append(bullet)
                    last_shot_time = current_time
                    shot_sound.play()
                    for _ in range(2):
                        shells.append(Shell(gun_center[0], gun_center[1]))

        mouse_pos = pygame.mouse.get_pos()
        player.update(mouse_pos)
        Max.update()

        attack_timer += 1
        if attack_timer >= attack_delay and Max.is_alive() and player_health > 0 and not death_animation:
            attack_timer = 0
            axes.append(Axe(screen_w, screen_h))

        bomb_timer += 1
        if bomb_timer >= bomb_delay and Max.is_alive() and player_health > 0 and not death_animation and Max.health <= 800:
            bomb_timer = 0
            x = random.randint(50, screen_w - 50)
            bombs.append(Bomb(x, -30, screen_h))
            bomb_fall_sound.play()

        axe_sound_timer += 1
        if axe_sound_timer >= AXE_SOUND_INTERVAL and Max.is_alive() and player_health > 0 and not death_animation:
            axe_sound_timer = 0
            axe_sound.play()

        if Max.health <= 600 and not machine_gun_spawned and Max.is_alive() and not death_animation:
            machine_gun_spawned = True
            machine_guns.append(MachineGun(screen_w, screen_h))

        if Max.health <= 400 and not machine_gun_top_spawned and Max.is_alive() and not death_animation:
            machine_gun_top_spawned = True
            machine_guns_top.append(MachineGunTop(screen_w, screen_h))

        for bullet in bullets[:]:
            bullet.update()
            if not bullet.active:
                bullets.remove(bullet)
                continue

            boss_center = (Max.x + Max.size//2, Max.y + Max.size//2)
            bullet_center = (bullet.x, bullet.y)
            dist = math.hypot(boss_center[0] - bullet_center[0], boss_center[1] - bullet_center[1])
            if dist < Max.size // 2:
                Max.take_damage(bullet.damage)
                bullets.remove(bullet)
                hit_sound.play()

        for shell in shells[:]:
            shell.update()
            if not shell.active:
                shells.remove(shell)

        for axe in axes[:]:
            axe.update()
            if not axe.active:
                axes.remove(axe)
                continue
            if axe.rect.colliderect(player.hitbox):
                damage_player(20)
                axe.active = False
                axes.remove(axe)

        for bomb in bombs[:]:
            reached_bottom = bomb.update()
            if bomb.active and bomb.get_rect().colliderect(player.hitbox):
                player_health -= 20
                explosions.append(Explosion(bomb.x, bomb.y, player))
                explosion_sound.play()
                bombs.remove(bomb)
                continue
            if reached_bottom:
                explosions.append(Explosion(bomb.x, bomb.y, player))
                explosion_sound.play()
                bombs.remove(bomb)
                continue
            if not bomb.active:
                bombs.remove(bomb)

        for exp in explosions[:]:
            if not exp.damage_dealt:
                dist = math.hypot(player.hitbox.centerx - exp.x, player.hitbox.centery - exp.y)
                if dist < exp.radius:
                    damage_player(exp.damage)
                    exp.damage_dealt = True
            if not exp.update():
                explosions.remove(exp)

        for mg in machine_guns[:]:
            mg.update()
            mg.shoot_timer += 1
            if mg.shoot_timer >= mg_shoot_delay:
                mg.shoot_timer = 0
                bullet = mg.shoot()
                machine_gun_bullets.append(bullet)
                machine_gun_sound.play()

        for bullet in machine_gun_bullets[:]:
            bullet.update()
            if not bullet.active:
                machine_gun_bullets.remove(bullet)
                continue
            dist = math.hypot(player.hitbox.centerx - bullet.x, player.hitbox.centery - bullet.y)
            if dist < bullet.radius + 5:
                damage_player(bullet.damage)
                bullet.active = False
                machine_gun_bullets.remove(bullet)

        for mg in machine_guns_top[:]:
            mg.update()
            mg.shoot_timer += 1
            if mg.shoot_timer >= mg_shoot_delay:
                mg.shoot_timer = 0
                bullet = mg.shoot()
                machine_gun_bullets_down.append(bullet)
                machine_gun_sound.play()

        for bullet in machine_gun_bullets_down[:]:
            bullet.update()
            if not bullet.active:
                machine_gun_bullets_down.remove(bullet)
                continue
            dist = math.hypot(player.hitbox.centerx - bullet.x, player.hitbox.centery - bullet.y)
            if dist < bullet.radius + 5:
                damage_player(bullet.damage)
                bullet.active = False
                machine_gun_bullets_down.remove(bullet)

        if player_health <= 0 and game_outcome is None:
            game_outcome = 'lose'
            run = False

        if not Max.is_alive() and not death_animation and game_outcome is None:
            death_animation = True
            death_start_time = current_time
            Max.start_accelerating()
            game_outcome = 'win'

        if death_animation:
            elapsed = current_time - death_start_time
            if elapsed >= DEATH_DURATION:
                run = False
            else:
                alpha = int(255 * (elapsed / DEATH_DURATION))
                white_surface.set_alpha(alpha)

        screen.fill((0, 0, 0))

        if debug:
            Max.draw_trajectory(screen)
            player.draw_debug(screen)

        Max.draw(screen)
        boss_center = (Max.x + Max.size//2, Max.y + Max.size//2)
        player.draw_gun(screen, boss_center)

        for axe in axes:
            axe.draw(screen)
        for bomb in bombs:
            bomb.draw(screen)
        for exp in explosions:
            exp.draw(screen)
        for bullet in bullets:
            bullet.draw(screen)
        for shell in shells:
            shell.draw(screen)
        for mg in machine_guns:
            mg.draw(screen)
        for bullet in machine_gun_bullets:
            bullet.draw(screen)
        for mg in machine_guns_top:
            mg.draw(screen)
        for bullet in machine_gun_bullets_down:
            bullet.draw(screen)

        if not death_animation and game_outcome is None:
            health_percent = Max.health / Max.max_health
            current_health_width = int(HEALTH_BAR_WIDTH * health_percent)
            pygame.draw.rect(screen, HEALTH_BAR_BG_COLOR,
                             (HEALTH_BAR_X, HEALTH_BAR_Y, HEALTH_BAR_WIDTH, HEALTH_BAR_HEIGHT))
            if current_health_width > 0:
                pygame.draw.rect(screen, HEALTH_BAR_FG_COLOR,
                                 (HEALTH_BAR_X, HEALTH_BAR_Y, current_health_width, HEALTH_BAR_HEIGHT))
            pygame.draw.rect(screen, (255, 255, 255),
                             (HEALTH_BAR_X, HEALTH_BAR_Y, HEALTH_BAR_WIDTH, HEALTH_BAR_HEIGHT), 2)
            hp_text = FONT.render(f"{Max.health}/{Max.max_health}", True, (255, 255, 255))
            text_rect = hp_text.get_rect(center=(HEALTH_BAR_X + HEALTH_BAR_WIDTH // 2,
                                                 HEALTH_BAR_Y + HEALTH_BAR_HEIGHT // 2))
            screen.blit(hp_text, text_rect)

            player_hp_percent = player_health / player_max_health
            player_current_width = int(PLAYER_HEALTH_BAR_WIDTH * player_hp_percent)
            pygame.draw.rect(screen, PLAYER_HEALTH_BG_COLOR,
                             (PLAYER_HEALTH_BAR_X, PLAYER_HEALTH_BAR_Y, PLAYER_HEALTH_BAR_WIDTH, PLAYER_HEALTH_BAR_HEIGHT))
            if player_current_width > 0:
                pygame.draw.rect(screen, PLAYER_HEALTH_FG_COLOR,
                                 (PLAYER_HEALTH_BAR_X, PLAYER_HEALTH_BAR_Y, player_current_width, PLAYER_HEALTH_BAR_HEIGHT))
            pygame.draw.rect(screen, (255, 255, 255),
                             (PLAYER_HEALTH_BAR_X, PLAYER_HEALTH_BAR_Y, PLAYER_HEALTH_BAR_WIDTH, PLAYER_HEALTH_BAR_HEIGHT), 2)
            hp_text_player = FONT.render(f"Player HP: {player_health}/{player_max_health}", True, (255, 255, 255))
            screen.blit(hp_text_player, (PLAYER_HEALTH_BAR_X, PLAYER_HEALTH_BAR_Y - 20))

            reload_remaining = max(0, RELOAD_DURATION - (current_time - last_shot_time))
            if reload_remaining > 0:
                seconds_left = reload_remaining / 1000.0
                reload_text = FONT.render(f"Reload: {seconds_left:.1f}s", True, (200, 200, 200))
                text_x = screen_w // 2 - reload_text.get_width() // 2
                text_y = HEALTH_BAR_Y + HEALTH_BAR_HEIGHT + 10
                screen.blit(reload_text, (text_x, text_y))

        if death_animation:
            screen.blit(white_surface, (0, 0))

        pygame.display.flip()
        clock.tick(60)

    pygame.quit()
    return 0 if game_outcome == 'win' else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('--ending', choices=['neutral', 'restart'], default='neutral')
    args = parser.parse_args()
    exit_code = run_boss_game(args.ending)
    sys.exit(exit_code)