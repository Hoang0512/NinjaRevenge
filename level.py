import math, os, random, pygame
from settings import *
from entities import (BambooPillar, CloneShuriken, Enemy, EnemyProjectile, Fireball,
                      FireZone, ShadowClone, Shuriken)

STAGES={1:{'name':'RUNG TRE','floor':(34,55,49),'accent':(69,135,91),'wall':(18,35,35)},2:{'name':'LANG TUYET','floor':(65,78,99),'accent':(174,213,239),'wall':(31,48,69)},3:{'name':'NUI LUA','floor':(67,39,34),'accent':(230,103,52),'wall':(42,22,24)}}
_PUFF_SURFACES = {}

class BossHazard:
    COLORS = {
        "impact": (255, 95, 70),
        "area": (255, 135, 55),
        "slow": (120, 205, 255),
        "vortex": (180, 225, 255),
        "shockwave": (255, 185, 90),
        "geyser": (255, 150, 50),     # cot dung nham phun (boss man 3)
        "magma": (230, 70, 40),       # vung dung nham nong chay (boss man 3)
        "spike": (150, 220, 255),     # tru bang trom len tu mat dat (boss man 2)
        "slash": (205, 150, 255),     # nhat kiem cua Hac Truc sau khi dich chuyen (boss man 1)
    }

    def __init__(self, kind, x, y, radius, damage, warning=0, duration=1,
                 vx=0.0, vy=0.0, slow_frames=0, max_radius=90):
        self.kind = kind
        self.x = float(x)
        self.y = float(y)
        self.radius = float(radius)
        self.max_radius = max_radius
        self.previous_radius = 0.0
        self.damage = int(round(damage * BOSS_DAMAGE_MULT))
        self.warning = warning
        self.duration = duration
        self.vx = vx
        self.vy = vy
        self.slow_frames = slow_frames
        self.damage_timer = 0
        self.hit = False
        self.warning_total = max(1, warning)
        self.duration_total = max(1, duration)
        self._draw_surface = None

    def _draw_layer(self, size):
        if self._draw_surface is None or self._draw_surface.get_size() != size:
            self._draw_surface = pygame.Surface(size, pygame.SRCALPHA)
        else:
            self._draw_surface.fill((0, 0, 0, 0))
        return self._draw_surface

    def update(self):
        if self.warning > 0:
            self.warning -= 1
            return False
        if self.duration <= 0:
            return False

        self.previous_radius = self.radius
        if self.kind == "shockwave":
            self.radius = min(self.max_radius, self.radius + 2.8)
        elif self.kind == "vortex":
            self.x += self.vx
            self.y += self.vy
            if self.x < 16 or self.x > WORLD_WIDTH - 16:
                self.vx *= -1
            if self.y < 48 or self.y > WORLD_HEIGHT - 20:
                self.vy *= -1

        self.duration -= 1
        self.damage_timer -= 1
        if self.damage_timer <= 0:
            self.damage_timer = 24
            return True
        return False

    @property
    def finished(self):
        return self.warning <= 0 and self.duration <= 0

    def contains(self, rect):
        nearest_x = max(rect.left, min(self.x, rect.right))
        nearest_y = max(rect.top, min(self.y, rect.bottom))
        distance = ((self.x - nearest_x) ** 2 + (self.y - nearest_y) ** 2) ** 0.5
        if self.kind == "shockwave":
            center_distance = ((self.x - rect.centerx) ** 2 +
                               (self.y - rect.centery) ** 2) ** 0.5
            return (self.previous_radius - 5 <= center_distance <= self.radius + 5)
        return distance <= self.radius

    def _draw_lava(self, surface):
        """Ve cot dung nham (geyser) va vung dung nham (magma): bao hieu nhap nhay -> phun len."""
        r = max(4, int(self.radius))
        color = self.COLORS[self.kind]
        pad = r + 6
        up = int(r * 1.7)
        layer = self._draw_layer((pad * 2, pad * 2 + up))
        c = (pad, pad + up)
        if self.warning > 0:
            k = 1.0 - self.warning / float(self.warning_total)
            pulse = 0.5 + 0.5 * math.sin(self.warning * 0.7)
            pygame.draw.circle(layer, (*color, int(40 + 80 * k)), c, max(2, int(r * (0.25 + 0.75 * k))))
            pygame.draw.circle(layer, (255, 230, 150, int(110 + 110 * pulse)), c, r, 2)
        elif self.kind == "geyser":
            life = self.duration / float(self.duration_total)
            pygame.draw.circle(layer, (255, 110, 40, int(150 + 90 * life)), c, r)
            for i in range(5):
                dx = (i - 2) * max(1, r // 3)
                h = int(r * 1.5 * (0.4 + 0.6 * life)) + (i % 2) * 3
                pygame.draw.line(layer, (255, 190, 70, 210), (c[0] + dx, c[1]), (c[0] + dx, c[1] - h), 2)
            pygame.draw.circle(layer, (255, 205, 95, 235), c, max(2, int(r * 0.62)))
            pygame.draw.circle(layer, (255, 250, 215, 255), c, max(1, int(r * 0.28)))
        else:
            age = self.duration_total - self.duration
            pygame.draw.circle(layer, (120, 22, 16, 150), c, r)
            pygame.draw.circle(layer, (255, 105, 40, 210), c, r, 2)
            for i in range(5):
                a = i * 1.26 + age * 0.045
                d = r * (0.25 + 0.5 * ((age * 0.02 + i * 0.37) % 1.0))
                bx, by = c[0] + math.cos(a) * d, c[1] + math.sin(a) * d * 0.8
                pygame.draw.circle(layer, (255, 175, 60, 230), (int(bx), int(by)), 1 + i % 2)
            layer.set_alpha(int(255 * min(1.0, self.duration / 25.0)))
        surface.blit(layer, (int(self.x) - pad, int(self.y) - c[1]))

    def _draw_burst(self, surface):
        """Tru bang (spike) hoac nhat kiem (slash): bao hieu nhap nhay -> bung ra trong chop mat."""
        r = max(4, int(self.radius))
        color = self.COLORS[self.kind]
        pad = r + 8
        layer = self._draw_layer((pad * 2, pad * 2))
        c = (pad, pad)
        if self.warning > 0:
            k = 1.0 - self.warning / float(self.warning_total)
            pulse = 0.5 + 0.5 * math.sin(self.warning * 0.8)
            pygame.draw.circle(layer, (*color, int(35 + 70 * k)), c, max(2, int(r * (0.3 + 0.7 * k))))
            pygame.draw.circle(layer, (255, 255, 255, int(110 + 110 * pulse)), c, r, 2)
        else:
            life = self.duration / float(self.duration_total)
            if self.kind == "spike":
                pygame.draw.circle(layer, (*color, int(90 + 90 * life)), c, r)
                for i in range(-2, 3):
                    h = int(r * (1.1 + 0.5 * (2 - abs(i)) * 0.5)) + 2
                    pygame.draw.polygon(layer, (225, 245, 255, 235),
                                        [(c[0] + i * max(2, r // 3) - 2, c[1]), (c[0] + i * max(2, r // 3), c[1] - h),
                                         (c[0] + i * max(2, r // 3) + 2, c[1])])
            else:
                w = max(1, int(3 * life) + 1)
                pygame.draw.line(layer, (255, 255, 255, 240), (c[0] - r, c[1] - r), (c[0] + r, c[1] + r), w)
                pygame.draw.line(layer, (*color, 230), (c[0] - r, c[1] + r), (c[0] + r, c[1] - r), w)
                pygame.draw.circle(layer, (*color, int(120 * life)), c, r, 2)
        surface.blit(layer, (int(self.x) - pad, int(self.y) - pad))

    def draw(self, surface):
        if self.kind in ("spike", "slash"):
            self._draw_burst(surface)
            return
        if self.kind in ("geyser", "magma"):
            self._draw_lava(surface)
            return
        color = self.COLORS[self.kind]
        width = 2 if self.warning > 0 else 1
        pygame.draw.circle(surface, color, (int(self.x), int(self.y)),
                           max(3, int(self.radius)), width)
        if self.warning > 0:
            pygame.draw.line(surface, color,
                             (int(self.x - 5), int(self.y)),
                             (int(self.x + 5), int(self.y)), 1)
            pygame.draw.line(surface, color,
                             (int(self.x), int(self.y - 5)),
                             (int(self.x), int(self.y + 5)), 1)


class Level:
    def __init__(self,level_number=1):
        self.level_number=max(1,min(3,int(level_number))); self.stage=STAGES[self.level_number]
        background_path = os.path.join("assets", "maps", f"Map{self.level_number}.png")
        background = pygame.image.load(background_path).convert()
        scale = max(WORLD_WIDTH / background.get_width(), WORLD_HEIGHT / background.get_height())
        background_size = (
            max(WORLD_WIDTH, round(background.get_width() * scale)),
            max(WORLD_HEIGHT, round(background.get_height() * scale)),
        )
        self.background = pygame.transform.scale(background, background_size)
        self.background_area = pygame.Rect(
            (self.background.get_width() - WORLD_WIDTH) // 2,
            (self.background.get_height() - WORLD_HEIGHT) // 2,
            WORLD_WIDTH,
            WORLD_HEIGHT,
        )
        self.enemies=[]; self.projectiles=[]; self.enemy_projectiles=[]; self.fire_zones=[]; self.clones=[]
        self.boss_hazards=[]; self.bamboo_pillars=[]; self.boss_decoys=[]; self.puffs=[]
        self.wave=0; self.max_waves=MAX_WAVES; self.boss_spawned=False; self.finished=False
        self.shake=0                 # so khung hinh rung man hinh (dia chan, chieu cuoi...)
        self.finale=None             # canh boss cuoi vo tan (man 3)
        self.last_boss_pos=None
        self.scheduled=[]            # [so khung hinh con lai, ham] - chieu thuc "tung dot" cua boss
        self.spawn_wave()

    def _make_guard(self, x, y, elite=False):
        e = Enemy(x, y, elite=elite)
        e.health += (self.level_number - 1) * 7 + max(0, self.wave - 1) * 2
        e.max_health = e.health
        e.speed += (self.level_number - 1) * .035
        return e

    def spawn_wave(self):
        self.wave += 1
        w = self.wave
        count = 2 + w // 2
        if self.level_number == 3 and w >= 4:
            count += 1
        count = min(7, count)
        elites = min(count - 1, {3: 1, 4: 1, 5: 1, 6: 2, 7: 2}.get(w, 3 if w >= 8 else 0))
        self.enemies = []
        for i in range(count):
            side = random.randrange(4)
            if side == 0: x, y = random.randint(12, WORLD_WIDTH - 42), 42
            elif side == 1: x, y = WORLD_WIDTH - 38, random.randint(48, WORLD_HEIGHT - 58)
            elif side == 2: x, y = random.randint(12, WORLD_WIDTH - 42), WORLD_HEIGHT - 58
            else: x, y = 8, random.randint(48, WORLD_HEIGHT - 58)
            self.enemies.append(self._make_guard(x, y, elite=(i < elites)))
        self.boss_spawned = False

    def _boss_phase_of(self, boss):
        return (1 if boss.health >= boss.max_health * 0.7
                else 2 if boss.health >= boss.max_health * 0.3 else 3)

    def _summon_minions(self, boss, count):
        alive = sum(1 for e in self.enemies if e.alive and not e.boss)
        count = max(0, min(count, 4 - alive))
        for i in range(count):
            side = -1 if i % 2 == 0 else 1
            x = boss.cx + side * (boss.body_w * 0.7 + 12 + 16 * (i // 2)) - 12
            x = max(12, min(WORLD_WIDTH - 42, x))
            y = max(48, min(WORLD_HEIGHT - 58, boss.foot_y - 31))
            self.enemies.append(self._make_guard(x, y, elite=(i == 2)))
            self.puffs.append([x + 12, y + 16, 0])

    def _schedule_boss_skill(self, boss, target):
        skill_sets = {
            1: ("charge", "afterimage", "sword_wave", "bamboo", "blade_storm", "shadow_step"),
            2: ("ice_arrows", "ice_zone", "ice_shield", "snow_vortex", "ice_spikes", "frost_nova"),
            3: ("quake", "fireball", "lava", "eruption", "magma_burst", "lava_wave",
                "magma_rain", "magma_armor"),
        }
        boss.boss_phase = phase = self._boss_phase_of(boss)
        ultimate = (boss.boss_ultimate_cooldown <= 0
                    and (phase == 3 or (phase == 2 and boss.enraged)))
        if ultimate:
            skill = "ultimate"
            boss.boss_ultimate_cooldown = 330 if self.level_number == 3 else 420
        else:
            available = skill_sets[self.level_number]
            if self.level_number == 3:
                # Quai thu mo dan chieu moi theo pha: pha 1 co 4 chieu, pha 2 co 6, pha 3 du 8.
                available = available[:{1: 4, 2: 6}.get(phase, len(available))]
                if boss.shield_health > 0:
                    available = tuple(s for s in available if s != "magma_armor")
            else:
                # Boss man 1, 2: pha 1 co 3 chieu, pha 2 co 5, pha 3 du 6 (chieu moi mo dan theo pha).
                available = available[:{1: 3, 2: 5}.get(phase, len(available))]
            choices = [s for s in available if s != boss.boss_last_skill] or list(available)
            skill = random.choice(choices)
        boss.boss_last_skill = skill

        boss.boss_skill_name = skill
        boss.boss_target_x = target.x + 13
        boss.boss_target_y = target.y + 15
        if skill == "quake":
            boss.boss_target_x = boss.cx
            boss.boss_target_y = boss.cy
        boss.boss_skill_windup = {1: 42, 2: 36, 3: 32}[phase]
        boss.boss_skill_timer = boss.boss_skill_windup
        lo, hi = {1: (150, 190), 2: (105, 145), 3: (70, 105)}[phase]
        cooldown = random.randint(lo, hi) * BOSS_SKILL_RATE
        if boss.enraged and phase < 3:
            cooldown *= 0.85
        boss.boss_skill_cooldown = int(cooldown)
        # Pha 3: 30% co hoi tung lien tiep chieu thu hai gan nhu ngay lap tuc.
        if phase == 3 and not ultimate and random.random() < 0.30:
            boss.boss_skill_cooldown = random.randint(10, 22)

    def _resolve_boss_skill(self, boss, target):
        x, y = boss.boss_target_x, boss.boss_target_y
        skill = boss.boss_skill_name
        bx, by = boss.cx, boss.cy
        strong = boss.boss_phase >= 2
        rage = boss.enraged
        clamp_x = lambda v: max(18, min(WORLD_WIDTH - 18, v))
        clamp_y = lambda v: max(46, min(WORLD_HEIGHT - 14, v))

        if skill == "charge":
            dx, dy = x - bx, y - by
            distance = max(1, (dx * dx + dy * dy) ** 0.5)
            step = min(64, distance)
            boss.x += dx / distance * step
            boss.y += dy / distance * step
            boss.clamp_to_arena()
            self.boss_hazards.append(BossHazard(
                "impact", boss.cx, boss.cy, 40, 18
            ))
        elif skill == "afterimage":
            for offset in ((-56, -28, 28, 56) if strong else (-28, 28)):
                strike_x = clamp_x(x + offset)
                self.boss_decoys.append([strike_x, y, 34])
                self.boss_hazards.append(BossHazard(
                    "impact", strike_x, y, 19, 14, warning=30
                ))
        elif skill == "sword_wave":
            angle = math.atan2(y - by, x - bx)
            for offset in ((-0.22, 0, 0.22) if strong else (0,)):
                self.enemy_projectiles.append(EnemyProjectile(
                    bx, by, 4.8 * BOSS_PROJECTILE_SPEED, angle + offset,
                    damage=12, boss=True, radius=5
                ))
        elif skill == "bamboo":
            for offset in ((-40, -20, 0, 20, 40) if strong else (-20, 0, 20)):
                self.bamboo_pillars.append(BambooPillar(clamp_x(x + offset), y))
        elif skill == "ice_arrows":
            angle = math.atan2(y - by, x - bx)
            for offset in ((-0.40, -0.20, 0, 0.20, 0.40) if rage else (-0.24, 0, 0.24)):
                self.enemy_projectiles.append(EnemyProjectile(
                    bx, by, 2.8 * BOSS_PROJECTILE_SPEED, angle + offset,
                    damage=8, boss=True, radius=5, target=target, homing=0.035
                ))
        elif skill == "ice_zone":
            self.boss_hazards.append(BossHazard(
                "slow", x, y, 34, 2, duration=120, slow_frames=30
            ))
            if strong:
                self.boss_hazards.append(BossHazard(
                    "slow", clamp_x(WORLD_WIDTH - x), y, 30, 2,
                    warning=20, duration=110, slow_frames=30
                ))
        elif skill == "ice_shield":
            boss.shield_max = 110
            boss.shield_health = 110
            boss.shield_timer = 300
        elif skill == "snow_vortex":
            self.boss_hazards.append(BossHazard(
                "vortex", x, y, 20, 4, duration=132, vx=0.9, vy=0.45,
                slow_frames=36
            ))
            if strong:
                self.boss_hazards.append(BossHazard(
                    "vortex", clamp_x(WORLD_WIDTH - x), y, 20, 4,
                    duration=132, vx=-0.9, vy=0.45, slow_frames=36
                ))
        elif skill == "quake":
            self.shake = max(self.shake, 14)
            self.boss_hazards.append(BossHazard(
                "shockwave", x, y, 0, 15 if rage else 12,
                duration=44 if rage else 40,
                max_radius=125 if rage else 110
            ))
        elif skill == "fireball":
            angle = math.atan2(y - by, x - bx)
            for offset in ((-0.22, 0.22) if rage else (0,)):
                self.enemy_projectiles.append(EnemyProjectile(
                    bx, by, 2.9 * BOSS_PROJECTILE_SPEED, angle + offset,
                    damage=0, boss=True, radius=7, target=target,
                    homing=0.012, explode_radius=38 if rage else 32
                ))
        elif skill == "lava":
            # Vung dung nham ton tai lau hon o pha sau; vung dau tien luon nam gan nguoi choi.
            for i in range(1 + (boss.boss_phase > 1) + (boss.boss_phase > 2)):
                if i == 0:
                    lava_x, lava_y = clamp_x(x + random.randint(-26, 26)), clamp_y(y + random.randint(-20, 20))
                else:
                    lava_x = random.randint(32, WORLD_WIDTH - 32)
                    lava_y = random.randint(55, WORLD_HEIGHT - 30)
                self.boss_hazards.append(BossHazard(
                    "magma", lava_x, lava_y, 30 if rage else 26,
                    6 if rage else 4, warning=30,
                    duration=170 + 45 * (boss.boss_phase - 1)
                ))
        elif skill == "blade_storm":
            # Kiem vu: vong kiem khi toa ra khap phia; pha 2 them vong thu hai xoay lech, pha 3 them vong thu ba.
            count = 14 if rage else 10

            def blade_ring(offset, speed, boss=boss, count=count):
                if not boss.alive:
                    return
                for i in range(count):
                    self.enemy_projectiles.append(EnemyProjectile(
                        boss.cx, boss.cy, speed * BOSS_PROJECTILE_SPEED, offset + i * math.tau / count,
                        damage=8, boss=True, radius=4
                    ))
            spin = random.uniform(0, math.tau)
            blade_ring(spin, 2.7)
            if strong:
                self.scheduled.append([22, lambda: blade_ring(spin + math.pi / count, 2.2)])
            if boss.boss_phase >= 3:
                self.scheduled.append([44, lambda: blade_ring(spin, 1.8)])
            self.shake = max(self.shake, 5)
        elif skill == "shadow_step":
            # Bong tram: bien mat, hien ra sat nguoi choi roi chem + phong kiem khi (bao hieu truoc 26 khung hinh).
            side = random.choice((-1, 1))
            sx, sy = clamp_x(x + side * 38), clamp_y(y - 6)
            self.puffs.append([boss.cx, boss.cy, 0])
            self.boss_hazards.append(BossHazard("slash", sx, sy, 26, 16, warning=26, duration=6))

            def ambush(boss=boss, sx=sx, sy=sy):
                if not boss.alive:
                    return
                boss.x = sx - 0.5 - boss.body_w / 2.0
                boss.y = sy - boss.body_h * 0.5 - 1
                boss.clamp_to_arena()
                self.puffs.append([boss.cx, boss.cy, 0])
                aim = math.atan2(target.y + 15 - boss.cy, target.x + 13 - boss.cx)
                spread = (-0.40, -0.20, 0, 0.20, 0.40) if boss.boss_phase >= 3 else (-0.22, 0, 0.22)
                for off in spread:
                    self.enemy_projectiles.append(EnemyProjectile(
                        boss.cx, boss.cy, 4.2 * BOSS_PROJECTILE_SPEED, aim + off,
                        damage=11, boss=True, radius=5
                    ))
                self.shake = max(self.shake, 6)
            self.scheduled.append([26, ambush])
        elif skill == "ice_spikes":
            # Bang tru: nhung hang tru bang trom len nhanh dan tu phia boss ve phia nguoi choi, tru cuoi roi dung cho ban.
            base = math.atan2(y - by, x - bx)
            for lane in ((0.0,) if not rage else (-0.32, 0.0, 0.32)):
                for i in range(1, 9):
                    d = 22 + i * 20
                    px, py = bx + math.cos(base + lane) * d, by + math.sin(base + lane) * d
                    if 14 <= px <= WORLD_WIDTH - 14 and 44 <= py <= WORLD_HEIGHT - 12:
                        self.boss_hazards.append(BossHazard(
                            "spike", px, py, 12, 9, warning=14 + i * 4, duration=14, slow_frames=24
                        ))
            self.boss_hazards.append(BossHazard(
                "spike", x, y, 17, 10, warning=48, duration=14, slow_frames=30
            ))
        elif skill == "frost_nova":
            # Bang chan: song bang lan rong lam cham, theo sau la vong manh bang.
            big = 122 if rage else 108
            self.boss_hazards.append(BossHazard(
                "shockwave", bx, by, 0, 9, warning=16, duration=44, max_radius=big, slow_frames=40
            ))

            def shards(boss=boss):
                if not boss.alive:
                    return
                for i in range(8):
                    self.enemy_projectiles.append(EnemyProjectile(
                        boss.cx, boss.cy, 1.9 * BOSS_PROJECTILE_SPEED, i * math.tau / 8 + 0.2,
                        damage=6, boss=True, radius=4
                    ))
            self.scheduled.append([20, shards])
            if rage:
                self.scheduled.append([36, lambda: self.boss_hazards.append(BossHazard(
                    "shockwave", boss.cx, boss.cy, 0, 7, duration=40, max_radius=84, slow_frames=30))])
            self.shake = max(self.shake, 8)
        elif skill == "eruption":
            # Cac cot dung nham phun len thanh nhieu vong quanh cho nguoi choi dung, vong ngoai no tre hon.
            rings = [(0, 26, 1), (38, 38, 6 + 2 * rage)]
            if boss.boss_phase >= 2:
                rings.append((68, 50, 10 + 2 * rage))
            spin = random.uniform(0, math.tau)
            for radius, delay, count in rings:
                for i in range(count):
                    a = spin + i * math.tau / count
                    self.boss_hazards.append(BossHazard(
                        "geyser", clamp_x(x + math.cos(a) * radius), clamp_y(y + math.sin(a) * radius * 0.7),
                        15, 9 + 3 * rage, warning=delay, duration=14
                    ))
            self.shake = max(self.shake, 8)
        elif skill == "lava_wave":
            # Song lua chay tu quai thu ve phia nguoi choi; pha 3 co 3 lan song.
            base = math.atan2(y - by, x - bx)
            for lane in ((0.0,) if boss.boss_phase < 3 else (-0.38, 0.0, 0.38)):
                for i in range(1, 10):
                    d = 28 + i * 22
                    px, py = bx + math.cos(base + lane) * d, by + math.sin(base + lane) * d
                    if 16 <= px <= WORLD_WIDTH - 16 and 46 <= py <= WORLD_HEIGHT - 14:
                        self.boss_hazards.append(BossHazard(
                            "geyser", px, py, 13, 10 if rage else 8, warning=14 + i * 4, duration=14
                        ))
            self.shake = max(self.shake, 6)
        elif skill == "magma_burst":
            count = 14 if rage else 10
            spin = random.uniform(0, math.tau)
            for i in range(count):
                self.enemy_projectiles.append(EnemyProjectile(
                    bx, by, 2.3 * BOSS_PROJECTILE_SPEED, spin + i * math.tau / count,
                    damage=7, boss=True, radius=5
                ))
            if boss.boss_phase >= 3:
                for i in range(count):
                    self.enemy_projectiles.append(EnemyProjectile(
                        bx, by, 1.5 * BOSS_PROJECTILE_SPEED, spin + (i + 0.5) * math.tau / count,
                        damage=7, boss=True, radius=5
                    ))
            self.shake = max(self.shake, 6)
        elif skill == "magma_rain":
            count = 9 + 3 * rage
            for i in range(count):
                if i == count - 1:
                    px, py = x, y                    # giot cuoi roi dung cho nguoi choi vua dung
                else:
                    a, d = random.uniform(0, math.tau), random.uniform(10, 80)
                    px, py = x + math.cos(a) * d, y + math.sin(a) * d * 0.75
                self.boss_hazards.append(BossHazard(
                    "geyser", clamp_x(px), clamp_y(py), 14, 8 + 2 * rage, warning=22 + i * 6, duration=14
                ))
        elif skill == "magma_armor":
            boss.shield_max = 140
            boss.shield_health = 140
            boss.shield_timer = 360
            self.boss_hazards.append(BossHazard(
                "shockwave", bx, by, 0, 8, duration=30, max_radius=78
            ))
            self.shake = max(self.shake, 12)
        elif skill == "ultimate":
            if self.level_number == 1:
                base = math.atan2(y - by, x - bx)
                for offset in (-72, -48, -24, 0, 24, 48, 72):
                    self.enemy_projectiles.append(EnemyProjectile(
                        bx, by, 3.4 * BOSS_PROJECTILE_SPEED,
                        base + offset / 65,
                        damage=10, boss=True, radius=5
                    ))
                for offset in (-60, -30, 0, 30, 60):
                    self.boss_hazards.append(BossHazard(
                        "impact", clamp_x(x + offset), y, 20, 10, warning=30
                    ))
                for i in range(12):
                    self.enemy_projectiles.append(EnemyProjectile(
                        bx, by, 2.0 * BOSS_PROJECTILE_SPEED, i * math.tau / 12,
                        damage=8, boss=True, radius=4
                    ))
                self.shake = max(self.shake, 14)
            elif self.level_number == 2:
                for _ in range(6):
                    self.boss_hazards.append(BossHazard(
                        "impact", random.randint(24, WORLD_WIDTH - 24),
                        random.randint(55, WORLD_HEIGHT - 28), 18, 10,
                        warning=30
                    ))
                self.boss_hazards.append(BossHazard(
                    "slow", WORLD_WIDTH / 2, WORLD_HEIGHT / 2, 82, 2,
                    warning=30, duration=100, slow_frames=30
                ))
                for i in range(8):
                    a = i * math.tau / 8
                    self.boss_hazards.append(BossHazard(
                        "spike", clamp_x(x + math.cos(a) * 42), clamp_y(y + math.sin(a) * 30),
                        13, 9, warning=36 + i * 3, duration=14, slow_frames=24
                    ))
                self.shake = max(self.shake, 14)
            else:
                for _ in range(7):
                    self.boss_hazards.append(BossHazard(
                        "impact", random.randint(24, WORLD_WIDTH - 24),
                        random.randint(55, WORLD_HEIGHT - 28),
                        23 if rage else 19,
                        15 if rage else 12,
                        warning=30
                    ))
                self.boss_hazards.append(BossHazard(
                    "shockwave", bx, by, 0,
                    12 if rage else 10,
                    warning=30, duration=44 if rage else 40,
                    max_radius=125 if rage else 112
                ))
                for i in range(12 if rage else 8):
                    self.enemy_projectiles.append(EnemyProjectile(
                        bx, by, 2.0 * BOSS_PROJECTILE_SPEED, i * math.tau / (12 if rage else 8),
                        damage=8, boss=True, radius=5
                    ))
                self.shake = max(self.shake, 26)
            boss.boss_weakened = 80

        boss.boss_skill_name = ""

    def _update_boss(self, boss, target):
        # Chuyen pha: goi them quan hau can moi khi boss xuong pha 2 / pha 3.
        phase = self._boss_phase_of(boss)
        if phase > boss.boss_last_phase:
            boss.boss_last_phase = phase
            boss.boss_phase = phase
            if self.level_number == 3:
                self.shake = max(self.shake, 24)
            self._summon_minions(boss, 2 if phase == 2 else 3)
        if boss.boss_ultimate_cooldown > 0:
            boss.boss_ultimate_cooldown -= 1
        if boss.boss_weakened > 0:
            boss.boss_weakened -= 1
            return
        if boss.boss_skill_timer > 0:
            boss.boss_skill_timer -= 1
            if boss.boss_skill_timer == 0:
                self._resolve_boss_skill(boss, target)
            return
        if boss.boss_skill_cooldown > 0:
            boss.boss_skill_cooldown -= 1
            return
        self._schedule_boss_skill(boss, target)

    def _scale_boss_damage(self, damage):
        if self.level_number == 3:
            return int(round(damage * 0.75))
        return damage

    def _apply_hazard(self, hazard, player, damage_tick):
        if hazard.kind == "shockwave":
            if hazard.hit:
                return
            targets = [
                clone for clone in self.clones
                if clone.health > 0 and hazard.contains(clone.rect)
            ]
            if hazard.contains(player.rect):
                targets.append(player)
            if not targets:
                return
            hazard.hit = True
            damage_tick = True
        elif not damage_tick:
            return

        if hazard.kind != "shockwave":
            targets = [
                clone for clone in self.clones
                if clone.health > 0 and hazard.contains(clone.rect)
            ]
            if hazard.contains(player.rect):
                targets.append(player)
        damage = self._scale_boss_damage(hazard.damage)
        for target in targets:
            if target is player:
                if damage:
                    player.take_damage(damage)
                if hazard.slow_frames:
                    player.apply_slow(hazard.slow_frames)
            else:
                target.take_damage(damage)

    def _run_scheduled(self):
        for item in self.scheduled[:]:
            item[0] -= 1
            if item[0] <= 0:
                self.scheduled.remove(item)
                item[1]()

    def update(self,player):
        self._run_scheduled()
        self._prune_clones()
        if self.shake > 0:
            self.shake -= 1
        for enemy in self.enemies:
            if enemy.boss:
                self.last_boss_pos = (enemy.cx, enemy.cy)
        for enemy in self.enemies:
            target = min(
                self.clones,
                key=lambda clone: (enemy.x - clone.x) ** 2 + (enemy.y - clone.y) ** 2,
                default=player
            )
            enemy.update(target)
            self.enemy_projectiles.extend(enemy.pending_projectiles)
            if enemy.boss:
                self._update_boss(enemy, target)

        for projectile in self.enemy_projectiles[:]:
            projectile.update()
            target_clone = next(
                (
                    clone for clone in self.clones
                    if clone.health > 0 and projectile.rect.colliderect(clone.rect)
                ),
                None
            )
            if target_clone is not None:
                if projectile.explode_radius:
                    self.boss_hazards.append(BossHazard(
                        "impact", projectile.x, projectile.y,
                        projectile.explode_radius,
                        12 if self.level_number == 3 and any(
                            enemy.boss and enemy.enraged for enemy in self.enemies
                        ) else 10
                    ))
                else:
                    damage = (self._scale_boss_damage(projectile.damage)
                              if projectile.boss else projectile.damage)
                    target_clone.take_damage(damage)
                self.enemy_projectiles.remove(projectile)
            elif projectile.rect.colliderect(player.rect):
                if projectile.explode_radius:
                    self.boss_hazards.append(BossHazard(
                        "impact", projectile.x, projectile.y,
                        projectile.explode_radius,
                        12 if self.level_number == 3 and any(
                            enemy.boss and enemy.enraged for enemy in self.enemies
                        ) else 10
                    ))
                else:
                    damage = (self._scale_boss_damage(projectile.damage)
                              if projectile.boss else projectile.damage)
                    player.take_damage(damage)
                self.enemy_projectiles.remove(projectile)
            elif projectile.lifetime<=0 or projectile.x<0 or projectile.x>WORLD_WIDTH or projectile.y<38 or projectile.y>WORLD_HEIGHT-10:
                self.enemy_projectiles.remove(projectile)

        self._prune_clones()
        for projectile in self.projectiles[:]:
            projectile.update()
            target = next(
                (
                    enemy for enemy in self.enemies
                    if enemy.alive and projectile.rect.colliderect(enemy.rect)
                ),
                None
            )
            if target is not None:
                died = target.take_hit(projectile.damage)
                if died:
                    player.score += 100 if target.boss else 25
                if isinstance(projectile, Fireball):
                    self.fire_zones.append(
                        FireZone(target.cx, target.cy)
                    )
                self.projectiles.remove(projectile)
            elif projectile.lifetime <= 0:
                if isinstance(projectile, Fireball):
                    self.fire_zones.append(FireZone(projectile.x, projectile.y))
                self.projectiles.remove(projectile)

        for zone in self.fire_zones[:]:
            active, damage_tick = zone.update()
            if damage_tick:
                for enemy in self.enemies:
                    if zone.contains(enemy.rect):
                        died = enemy.take_hit(8)
                        if died:
                            player.score += 100 if enemy.boss else 25
            if not active:
                self.fire_zones.remove(zone)

        for hazard in self.boss_hazards[:]:
            damage_tick = hazard.update()
            self._apply_hazard(hazard, player, damage_tick)
            if hazard.finished:
                self.boss_hazards.remove(hazard)

        self.bamboo_pillars = [
            pillar for pillar in self.bamboo_pillars if pillar.update()
        ]
        for pillar in self.bamboo_pillars:
            if pillar.rect.colliderect(player.rect):
                if player.rect.centerx < pillar.x:
                    player.x = max(8, pillar.rect.left - 25)
                else:
                    player.x = min(WORLD_WIDTH - 34, pillar.rect.right - 3)

        self.boss_decoys = [
            [x, y, lifetime - 1]
            for x, y, lifetime in self.boss_decoys
            if lifetime > 1
        ]

        for clone in self.clones[:]:
            target = clone.update(self.enemies)
            if target is not None:
                # Phan than nem phi tieu that (nhin thay duoc) vao ke dich gan nhat.
                self.projectiles.append(CloneShuriken(clone, target.cx, target.cy))
            if clone.lifetime <= 0:
                self.puffs.append([clone.x + 13, clone.y + 18, 0])
                self.clones.remove(clone)
        for puff in self.puffs:
            puff[2] += 1
        self.puffs = [p for p in self.puffs if p[2] < 22]

        self.enemies=[e for e in self.enemies if e.alive]
        # Boss chet thi quan hau can bien mat luon, man choi ket thuc.
        if self.boss_spawned and not any(e.boss for e in self.enemies):
            self.enemies = []
        if not self.enemies:
            if self.wave<self.max_waves:self.spawn_wave()
            elif not self.boss_spawned:
                boss = Enemy(0, 80, boss=True)
                boss.x = WORLD_WIDTH / 2 - boss.body_w / 2
                boss.clamp_to_arena()
                # Moi chuong co mot Boss rieng, gan voi mach truyen va muc do kho.
                boss_data = {
                    1: ("Hac Truc Kiem Si", 240, 0.04),
                    2: ("Tuyet Nu Phap Su", 340, 0.07),
                    3: ("Hoa Son Quai Thu", 560, 0.12),
                }
                boss.name, boss.health, speed_bonus = boss_data[self.level_number]
                boss.set_character_animation({1: "bamboo_samurai", 2: "ice_witch", 3: "lava_beast"}[self.level_number])
                boss.health = int(boss.health * BOSS_HP_MULT)
                boss.max_health = boss.health
                boss.speed += speed_bonus
                self.enemies = [boss]
                self.boss_spawned = True
            else:self._advance_finale()

    FINALE_FRAMES = 170

    def _advance_finale(self):
        """Man 1, 2: ket thuc ngay. Man 3: boss cuoi vo tan trong ~3 giay roi moi chuyen sang man ket."""
        if self.level_number != 3:
            self.finished = True
            return
        if self.finale is None:
            bx, by = self.last_boss_pos or (WORLD_WIDTH / 2, WORLD_HEIGHT / 2)
            rnd = random.Random(5)
            embers = [(rnd.uniform(-1.7, 1.7), rnd.uniform(-2.8, -0.4), rnd.choice(
                ((255, 190, 70), (255, 120, 45), (255, 235, 160)))) for _ in range(46)]
            self.finale = {"x": bx, "y": by, "t": 0, "embers": embers}
            self.enemy_projectiles.clear()
            self.boss_hazards.clear()
            self.bamboo_pillars.clear()
            self.fire_zones.clear()
            self.shake = 60
        self.finale["t"] += 1
        if self.finale["t"] % 24 == 1 and self.finale["t"] < 110:
            self.shake = max(self.shake, 14)
        if self.finale["t"] >= self.FINALE_FRAMES:
            self.finished = True

    def finale_whiteout(self):
        """Do trang man hinh (0..255) o cuoi canh boss vo tan."""
        if not self.finale:
            return 0
        return int(255 * max(0.0, min(1.0, (self.finale["t"] - 120) / 50.0)))

    def _draw_finale(self, surface):
        f = self.finale
        t, x, y = f["t"], int(f["x"]), int(f["y"])
        if t < 16:
            flash = pygame.Surface((WORLD_WIDTH, WORLD_HEIGHT), pygame.SRCALPHA)
            flash.fill((255, 240, 200, int(230 * (1 - t / 16))))
            surface.blit(flash, (0, 0))
        for k, (speed, width) in enumerate(((2.6, 3), (1.7, 2), (1.0, 1))):
            radius = int(t * speed) - k * 10
            if radius > 2:
                fade = max(0.0, 1.0 - t / 150.0)
                col = (255, int(190 - 45 * k), int(90 - 20 * k))
                ring = pygame.Surface((radius * 2 + 6, radius * 2 + 6), pygame.SRCALPHA)
                pygame.draw.circle(ring, (*col, int(210 * fade)), (radius + 3, radius + 3), radius, width)
                surface.blit(ring, (x - radius - 3, y - radius - 3))
        if t > 30:
            beam = pygame.Surface((14, y), pygame.SRCALPHA)
            beam.fill((255, 225, 150, min(120, (t - 30) * 2)))
            surface.blit(beam, (x - 7, 0))
        for vx, vy, col in f["embers"]:
            ex = x + vx * t * 0.8
            ey = y + vy * t * 0.8 + 0.012 * t * t
            if t < 130 or (int(ex) + int(ey)) % 2:
                pygame.draw.rect(surface, col, (int(ex), int(ey), 2, 2))

    def _prune_clones(self):
        alive = []
        for clone in self.clones:
            if clone.health > 0:
                alive.append(clone)
            else:
                self.puffs.append([clone.x + 13, clone.y + 18, 0])
        self.clones = alive

    def activate_skill(self, player, slot):
        if slot == 5:
            # Chi mot phan than cung luc: goi lai se thay the phan than cu.
            for old in self.clones:
                self.puffs.append([old.x + 13, old.y + 18, 0])
            clone = ShadowClone(player)
            self.clones = [clone]
            self.puffs.append([clone.x + 13, clone.y + 18, 0])
        elif slot == 6:
            self.projectiles.append(Fireball(player))

    def shoot_basic_shuriken(self, player, direction_x=None, direction_y=None):
        projectile = Shuriken(player, direction_x, direction_y)
        projectile.damage = 18
        projectile.speed = 4.8
        projectile.lifetime = 110
        projectile.radius = 5
        self.projectiles.append(projectile)

    def draw_effects(self, surface):
        for zone in self.fire_zones:
            zone.draw(surface)
        for hazard in self.boss_hazards:
            hazard.draw(surface)
        for pillar in self.bamboo_pillars:
            pillar.draw(surface)
        if self.finale:
            self._draw_finale(surface)
        for decoy in self.boss_decoys:
            x, y = decoy[0], decoy[1]
            pygame.draw.circle(surface, (180, 130, 255), (int(x), int(y)), 14, 1)
            pygame.draw.line(surface, (180, 130, 255),
                             (int(x - 9), int(y)), (int(x + 9), int(y)), 2)
        for boss in self.enemies:
            if boss.boss and boss.boss_skill_timer > 0:
                target = (int(boss.boss_target_x), int(boss.boss_target_y))
                color = (255, 115, 85) if boss.boss_phase == 3 else (255, 210, 105)
                pygame.draw.circle(surface, color, target, 28, 2)
                pygame.draw.line(
                    surface, color,
                    (int(boss.cx), int(boss.cy)), target, 1
                )
        for projectile in self.projectiles:
            projectile.draw(surface)
        for projectile in self.enemy_projectiles:
            projectile.draw(surface)
        for clone in self.clones:
            clone.draw(surface)
        for x, y, age in self.puffs:
            r = 6 + age
            ring = _PUFF_SURFACES.get(age)
            if ring is None:
                ring = pygame.Surface((r * 2 + 4, r * 2 + 4), pygame.SRCALPHA)
                pygame.draw.circle(
                    ring, (200, 160, 255, int(220 * (1 - age / 22))),
                    (r + 2, r + 2), r, 2
                )
                _PUFF_SURFACES[age] = ring
            surface.blit(ring, (int(x - r - 2), int(y - r - 2)))

    def draw_background(self,surface):
        surface.blit(self.background, (0, 0), self.background_area)
