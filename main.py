import asyncio  # <--- Wajib ada untuk Web
import pygame
import random
import math
import colorsys
from enum import Enum
from collections import namedtuple

# --- INISIALISASI ---
pygame.init()

# --- KONFIGURASI FONT ---
font_score = pygame.font.Font(None, 28)
font_gameover = pygame.font.Font(None, 50)
font_instruction = pygame.font.Font(None, 24)
font_floating = pygame.font.Font(None, 30) 
font_bonus = pygame.font.Font(None, 35)
font_pause = pygame.font.Font(None, 60)

class Direction(Enum):
    RIGHT = 1
    LEFT = 2
    UP = 3
    DOWN = 4

Point = namedtuple('Point', 'x, y')

# --- WARNA ---
WHITE = (255, 255, 255)
BLACK = (15, 15, 25) 
RED_TEXT = (255, 50, 50)
GRAY_TEXT = (200, 200, 200)

SNAKE_MAIN = (50, 205, 50)
SNAKE_ACCENT = (34, 139, 34)
ENEMY_MAIN = (138, 43, 226)
ENEMY_ACCENT = (75, 0, 130)
APPLE_RED = (220, 20, 60)
GOLD_COLOR = (255, 215, 0)
OVERLAY_COLOR = (0, 0, 0, 180)

BLOCK_SIZE = 20
RADIUS = BLOCK_SIZE // 2
INITIAL_SPEED = 5
NUM_APPLES = 3

# --- CLASS EFEK ---

class FloatingText:
    def __init__(self, x, y, text, color):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 30
        self.y_speed = 1.5

    def update(self):
        self.y -= self.y_speed
        self.life -= 1

    def draw(self, surface, offset_x=0, offset_y=0):
        if self.life > 0:
            alpha = min(255, self.life * 10)
            txt_surf = font_floating.render(self.text, True, self.color)
            txt_surf.set_alpha(alpha)
            surface.blit(txt_surf, (self.x + offset_x, self.y + offset_y))

class Particle:
    def __init__(self, x, y, color):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(3, 7)
        self.life = random.randint(20, 40)
        self.vx = random.uniform(-5, 5)
        self.vy = random.uniform(-5, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        self.size -= 0.2

    def draw(self, surface, offset_x=0, offset_y=0):
        if self.life > 0 and self.size > 0:
            s = pygame.Surface((int(self.size*2), int(self.size*2)), pygame.SRCALPHA)
            pygame.draw.circle(s, (*self.color, 150), (int(self.size), int(self.size)), int(self.size))
            surface.blit(s, (int(self.x) + offset_x, int(self.y) + offset_y))

# --- CLASS GAME ---

class SnakeGameFestival:

    def __init__(self, w=640, h=480):
        self.w = w
        self.h = h
        self.display = pygame.display.set_mode((self.w, self.h))
        pygame.display.set_caption('Snake FESTIVAL: Web Edition')
        self.clock = pygame.time.Clock()
        self.reset()

    def reset(self):
        self.direction = Direction.RIGHT
        self.head = Point(self.w/2, self.h/2)
        self.snake = [self.head,
                      Point(self.head.x-BLOCK_SIZE, self.head.y),
                      Point(self.head.x-(2*BLOCK_SIZE), self.head.y)]
        
        self.enemy_direction = Direction.DOWN
        self.enemy_head = Point(BLOCK_SIZE * 3, BLOCK_SIZE * 3)
        self.enemy_body = [self.enemy_head,
                           Point(self.enemy_head.x, self.enemy_head.y-BLOCK_SIZE),
                           Point(self.enemy_head.x, self.enemy_head.y-(2*BLOCK_SIZE))]

        self.score = 0
        self.level = 1
        self.current_speed = INITIAL_SPEED
        self.game_over = False 
        self.paused = False
        
        self.gold_apple = None
        self.gold_timer = 0
        self.foods = [] 
        self._place_food()
        
        self.particles = []
        self.floating_texts = []
        self.shake_timer = 0
        self.frenzy_timer = 0
        self.hue = 0 

    def _place_food(self):
        while len(self.foods) < NUM_APPLES:
            x = random.randint(0, (self.w-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
            y = random.randint(0, (self.h-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
            food = Point(x, y)
            occupied = self.snake + self.enemy_body + self.foods
            if self.gold_apple: occupied.append(self.gold_apple)
            
            if food not in occupied:
                self.foods.append(food)

    def _spawn_gold_apple(self):
        if self.gold_apple is None and random.random() < 0.015: 
            while True:
                x = random.randint(0, (self.w-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
                y = random.randint(0, (self.h-BLOCK_SIZE)//BLOCK_SIZE)*BLOCK_SIZE
                pt = Point(x, y)
                occupied = self.snake + self.enemy_body + self.foods
                if pt not in occupied:
                    self.gold_apple = pt
                    self.gold_timer = 150 
                    break

    def play_step(self):
        # 1. INPUT
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return True, self.score
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE or event.key == pygame.K_p:
                    self.paused = not self.paused
                
                if not self.paused:
                    if event.key == pygame.K_LEFT and self.direction != Direction.RIGHT:
                        self.direction = Direction.LEFT
                    elif event.key == pygame.K_RIGHT and self.direction != Direction.LEFT:
                        self.direction = Direction.RIGHT
                    elif event.key == pygame.K_UP and self.direction != Direction.DOWN:
                        self.direction = Direction.UP
                    elif event.key == pygame.K_DOWN and self.direction != Direction.UP:
                        self.direction = Direction.DOWN

        if self.paused:
            self._update_ui()
            self.clock.tick(self.current_speed)
            return self.game_over, self.score

        # 2. LOGIC
        self._move(self.direction)
        self.snake.insert(0, self.head)
        
        self._move_enemy()
        self._spawn_gold_apple()

        if self.gold_apple:
            self.gold_timer -= 1
            if self.gold_timer <= 0: self.gold_apple = None
            
        if self.frenzy_timer > 0:
            self.frenzy_timer -= 1
            self._magnet_food()

        if self.shake_timer > 0:
            self.shake_timer -= 1

        for p in self.particles: p.update()
        self.particles = [p for p in self.particles if p.life > 0]
        
        for ft in self.floating_texts: ft.update()
        self.floating_texts = [ft for ft in self.floating_texts if ft.life > 0]

        reward = 0

        # 3. COLLISION
        if self.head in self.snake[1:]:
            self.game_over = True
            reward = -10
            self.shake_timer = 20 
        
        if self.head in self.enemy_body:
            self.game_over = True
            reward = -10
            self.shake_timer = 20

        if self.game_over:
            self.score += reward
            self._update_ui()
            return self.game_over, self.score

        # 4. EAT
        ate = False
        eat_index = -1
        for i, food in enumerate(self.foods):
            dist = math.hypot(self.head.x - food.x, self.head.y - food.y)
            if dist < BLOCK_SIZE:
                eat_index = i
                break
        
        if eat_index != -1:
            ate = True
            reward = 10
            del self.foods[eat_index]
            self._place_food()
            self._spawn_particles(self.head.x, self.head.y, APPLE_RED)
            self.floating_texts.append(FloatingText(self.head.x, self.head.y, "+10", WHITE))

        elif self.gold_apple and math.hypot(self.head.x - self.gold_apple.x, self.head.y - self.gold_apple.y) < BLOCK_SIZE:
            ate = True
            reward = 50
            self.gold_apple = None
            self.frenzy_timer = 150 
            self.shake_timer = 10   
            self._spawn_particles(self.head.x, self.head.y, GOLD_COLOR, count=20)
            self.floating_texts.append(FloatingText(self.head.x, self.head.y, "FRENZY!!", GOLD_COLOR))

        if ate:
            self.score += reward
            self.level = 1 + (self.score // 50)
            self.current_speed = INITIAL_SPEED + (self.level - 1)
        else:
            self.snake.pop()

        self._update_ui()
        self.clock.tick(self.current_speed)
        return self.game_over, self.score

    def _magnet_food(self):
        new_foods = []
        for food in self.foods:
            fx, fy = food.x, food.y
            if fx < self.head.x: fx += 2
            elif fx > self.head.x: fx -= 2
            if fy < self.head.y: fy += 2
            elif fy > self.head.y: fy -= 2
            new_foods.append(Point(fx, fy))
        self.foods = new_foods

    def _spawn_particles(self, x, y, color, count=10):
        for _ in range(count):
            self.particles.append(Particle(x + RADIUS, y + RADIUS, color))

    def _move(self, direction):
        x = self.head.x
        y = self.head.y
        if direction == Direction.RIGHT: x += BLOCK_SIZE
        elif direction == Direction.LEFT: x -= BLOCK_SIZE
        elif direction == Direction.DOWN: y += BLOCK_SIZE
        elif direction == Direction.UP: y -= BLOCK_SIZE
        
        if x >= self.w: x = 0
        elif x < 0: x = self.w - BLOCK_SIZE
        if y >= self.h: y = 0
        elif y < 0: y = self.h - BLOCK_SIZE
            
        self.head = Point(x, y)

    def _move_enemy(self):
        possible = [Direction.RIGHT, Direction.LEFT, Direction.UP, Direction.DOWN]
        safe = []
        for d in possible:
            tx, ty = self.enemy_head.x, self.enemy_head.y
            if d == Direction.RIGHT: tx += BLOCK_SIZE
            elif d == Direction.LEFT: tx -= BLOCK_SIZE
            elif d == Direction.DOWN: ty += BLOCK_SIZE
            elif d == Direction.UP: ty -= BLOCK_SIZE
            
            if tx >= self.w: tx = 0
            elif tx < 0: tx = self.w - BLOCK_SIZE
            if ty >= self.h: ty = 0
            elif ty < 0: ty = self.h - BLOCK_SIZE
            
            if Point(tx, ty) not in self.enemy_body: safe.append(d)

        move = self.enemy_direction
        if safe:
            if self.enemy_direction in safe and random.random() < 0.8: pass
            else: move = random.choice(safe)
        self.enemy_direction = move
        
        x, y = self.enemy_head.x, self.enemy_head.y
        if move == Direction.RIGHT: x += BLOCK_SIZE
        elif move == Direction.LEFT: x -= BLOCK_SIZE
        elif move == Direction.DOWN: y += BLOCK_SIZE
        elif move == Direction.UP: y -= BLOCK_SIZE
        
        if x >= self.w: x = 0
        elif x < 0: x = self.w - BLOCK_SIZE
        if y >= self.h: y = 0
        elif y < 0: y = self.h - BLOCK_SIZE
        
        self.enemy_head = Point(x, y)
        self.enemy_body.insert(0, self.enemy_head)
        
        ate = False
        for i, f in enumerate(self.foods):
            if math.hypot(x-f.x, y-f.y) < BLOCK_SIZE:
                del self.foods[i]
                self._place_food()
                ate = True
                break
        
        if not ate:
            self.enemy_body.pop()

    def _get_rainbow_color(self, offset=0):
        h = (self.hue + offset) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 1.0, 1.0)
        return (int(r*255), int(g*255), int(b*255))

    def _draw_styled_snake(self, body, main_color, accent_color, is_player=True, shake_x=0, shake_y=0):
        if not body: return
        
        for i in range(len(body) - 1):
            curr = body[i]
            prev = body[i+1]
            cx, cy = curr.x + RADIUS + shake_x, curr.y + RADIUS + shake_y
            px, py = prev.x + RADIUS + shake_x, prev.y + RADIUS + shake_y
            
            color_to_use = main_color
            if is_player and self.frenzy_timer > 0:
                color_to_use = self._get_rainbow_color(i * 0.05)

            if math.hypot(cx-px, cy-py) > BLOCK_SIZE * 1.5:
                pygame.draw.circle(self.display, color_to_use, (int(cx), int(cy)), RADIUS)
                pygame.draw.circle(self.display, color_to_use, (int(px), int(py)), RADIUS)
                continue

            pygame.draw.line(self.display, color_to_use, (cx, cy), (px, py), BLOCK_SIZE)
            pygame.draw.circle(self.display, color_to_use, (int(cx), int(cy)), RADIUS)

        head = body[0]
        hx, hy = int(head.x + RADIUS + shake_x), int(head.y + RADIUS + shake_y)
        head_color = accent_color
        if is_player and self.frenzy_timer > 0: head_color = WHITE
        
        pygame.draw.circle(self.display, head_color, (hx, hy), RADIUS + 1)
        
        direction = self.direction if is_player else self.enemy_direction
        eye_offset_x, eye_offset_y = 0, 0
        if direction == Direction.RIGHT: eye_offset_x = 4
        elif direction == Direction.LEFT: eye_offset_x = -4
        elif direction == Direction.UP: eye_offset_y = -4
        elif direction == Direction.DOWN: eye_offset_y = 4
        
        if direction in [Direction.UP, Direction.DOWN]:
            pygame.draw.circle(self.display, WHITE, (hx - 4, hy + eye_offset_y), 4)
            pygame.draw.circle(self.display, WHITE, (hx + 4, hy + eye_offset_y), 4)
            pygame.draw.circle(self.display, BLACK, (hx - 4, hy + eye_offset_y), 2)
            pygame.draw.circle(self.display, BLACK, (hx + 4, hy + eye_offset_y), 2)
        else:
            pygame.draw.circle(self.display, WHITE, (hx + eye_offset_x, hy - 4), 4)
            pygame.draw.circle(self.display, WHITE, (hx + eye_offset_x, hy + 4), 4)
            pygame.draw.circle(self.display, BLACK, (hx + eye_offset_x, hy - 4), 2)
            pygame.draw.circle(self.display, BLACK, (hx + eye_offset_x, hy + 4), 2)

    def _update_ui(self):
        shake_x = 0
        shake_y = 0
        if self.shake_timer > 0:
            shake_x = random.randint(-4, 4)
            shake_y = random.randint(-4, 4)

        bg_color = BLACK
        if self.frenzy_timer > 0:
            bg_h = (self.hue + 0.5) % 1.0 
            r, g, b = colorsys.hsv_to_rgb(bg_h, 0.4, 0.2)
            bg_color = (int(r*255), int(g*255), int(b*255))
        
        self.display.fill(bg_color)
        
        self.hue += 0.02
        if self.hue > 1: self.hue -= 1

        grid_color = (30, 30, 40)
        for x in range(0, self.w, BLOCK_SIZE):
            pygame.draw.line(self.display, grid_color, (x + shake_x, 0), (x + shake_x, self.h))
        for y in range(0, self.h, BLOCK_SIZE):
            pygame.draw.line(self.display, grid_color, (0, y + shake_y), (self.w, y + shake_y))

        for food in self.foods:
            pygame.draw.circle(self.display, APPLE_RED, (int(food.x+RADIUS+shake_x), int(food.y+RADIUS+shake_y)), RADIUS - 2)
        
        if self.gold_apple:
            blink = (self.gold_timer // 5) % 2 == 0
            c = GOLD_COLOR if blink else WHITE
            pygame.draw.circle(self.display, c, (int(self.gold_apple.x+RADIUS+shake_x), int(self.gold_apple.y+RADIUS+shake_y)), RADIUS+2)

        self._draw_styled_snake(self.enemy_body, ENEMY_MAIN, ENEMY_ACCENT, False, shake_x, shake_y)
        self._draw_styled_snake(self.snake, SNAKE_MAIN, SNAKE_ACCENT, True, shake_x, shake_y)

        for p in self.particles: p.draw(self.display, shake_x, shake_y)
        for ft in self.floating_texts: ft.draw(self.display, shake_x, shake_y)

        sc = font_score.render(f"Score: {self.score}", True, WHITE)
        lv = font_score.render(f"Level: {self.level}", True, GOLD_COLOR)
        self.display.blit(sc, (10, 10))
        self.display.blit(lv, (10, 35))
        
        if self.frenzy_timer > 0:
            frenzy_txt = font_bonus.render("!!! FRENZY MODE !!!", True, self._get_rainbow_color())
            rect = frenzy_txt.get_rect(center=(self.w//2, 40))
            self.display.blit(frenzy_txt, rect)

        if self.paused:
            overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            overlay.fill(OVERLAY_COLOR)
            self.display.blit(overlay, (0, 0))
            t = font_pause.render("PAUSED", True, WHITE)
            self.display.blit(t, t.get_rect(center=(self.w//2, self.h//2)))

        if self.game_over:
            overlay = pygame.Surface((self.w, self.h), pygame.SRCALPHA)
            overlay.fill(OVERLAY_COLOR)
            self.display.blit(overlay, (0, 0))
            t1 = font_gameover.render("GAME OVER", True, RED_TEXT)
            t2 = font_instruction.render(f"Final Score: {self.score}", True, WHITE)
            t3 = font_instruction.render("Press [ENTER] to Restart", True, GRAY_TEXT)
            
            self.display.blit(t1, t1.get_rect(center=(self.w//2, self.h//2 - 30)))
            self.display.blit(t2, t2.get_rect(center=(self.w//2, self.h//2 + 20)))
            self.display.blit(t3, t3.get_rect(center=(self.w//2, self.h//2 + 60)))

        pygame.display.flip()

# --- BAGIAN PENTING UNTUK MENGATASI LAYAR HITAM ---
async def main():
    game = SnakeGameFestival()
    while True:
        game_over, score = game.play_step()
        
        # Cek jika window ditutup manual
        if isinstance(game_over, bool) and not game_over and score is True:
             break
             
        if game_over:
            waiting = True
            while waiting:
                for event in pygame.event.get():
                    if event.type == pygame.QUIT:
                        pygame.quit()
                        return
                    if event.type == pygame.KEYDOWN:
                        if event.key == pygame.K_q:
                            pygame.quit()
                            return
                        if event.key == pygame.K_RETURN:
                            game.reset()
                            waiting = False
                
                # INI KUNCINYA: Memberi napas ke browser saat game over
                await asyncio.sleep(0)
        
        # INI KUNCINYA: Memberi napas ke browser saat main game
        await asyncio.sleep(0)

if __name__ == '__main__':
    asyncio.run(main())