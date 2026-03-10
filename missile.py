import curses
import math
import random
import time
import os
import json

# =============================================================================
# MISSILE COMMAND: TERMINAL EDITION
# =============================================================================

VERSION = "1.0.1"
HIGH_SCORE_FILE = "highscore.txt"

INTRO_ART = r"""
    __  ___ _             _  __         ______                                          __
   /  |/  /(_)_____ _____(_)/ /___     / ____/___  ____ ___  ____ ___  ____ _____  ____/ /
  / /|_/ // // ___// ___// // / _ \   / /   / __ \/ __ `__ \/ __ `__ \/ __ `/ __ \/ __  / 
 / /  / // /(__  )(__  )/ // /  __/  / /___/ /_/ / / / / / / / / / / / /_/ / / / / /_/ /  
/_/  /_//_//____//____//_//_/\___/   \____/\____/_/ /_/ /_/_/ /_/ /_/\__,_/_/ /_/\__,_/   
                                                                                          
          TERMINAL DEFENSE v1.0 | [SPACE] TO START | [Q] TO ABANDON MISSION
"""

class Colors:
    ENEMY = 1
    PLAYER = 2
    EXPLOSION = 3
    CITY = 4
    BASE = 5
    CURSOR = 6
    TRAIL = 7
    HUD = 8
    ALERT = 9
    SUCCESS = 10

class Physics:
    GRAVITY = 0.0 # Constant speed requires no gravity
    
class Missile:
    def __init__(self, x, y, tx, ty, speed, is_enemy=True, ammo_type="Normal"):
        self.x = float(x)
        self.y = float(y)
        self.start_x = x
        self.start_y = y
        self.target_x = float(tx)
        self.target_y = float(ty)
        self.is_enemy = is_enemy
        self.ammo_type = ammo_type
        
        # Calculate initial velocity
        dx = self.target_x - self.x
        dy = self.target_y - self.y
        dist = math.sqrt(dx**2 + dy**2)
        
        # Speed adjustments
        if ammo_type == "Fast": speed *= 1.8
        elif ammo_type == "Slow": speed *= 0.8
        
        self.vx = (dx / dist) * speed
        self.vy = (dy / dist) * speed
        
        # No initial boost for constant speed
        
        self.active = True
        self.trail = []
        self.trail_max = 8 if not is_enemy else 5
        self.age = 0
        
        # Wave specific quirks
        self.is_splitter = False
        self.split_timer = -1
        
    def update(self, gravity=Physics.GRAVITY):
        self.age += 1
        if self.age % 2 == 0:
            self.trail.append((int(self.x), int(self.y)))
        if len(self.trail) > self.trail_max:
            self.trail.pop(0)
            
        self.x += self.vx
        self.y += self.vy
        self.vy += gravity 
        
        if not self.is_enemy:
            # Player missile proximity to target
            dist_to_target = math.sqrt((self.x - self.target_x)**2 + (self.y - self.target_y)**2)
            if dist_to_target < 1.2:
                self.active = False
                return True
        else:
            if self.y >= 23:
                self.active = False
                return True
        
        if self.x < -10 or self.x > 90 or self.y > 25:
            self.active = False
            
        return False

class Explosion:
    def __init__(self, x, y, color=Colors.EXPLOSION):
        self.x = int(x)
        self.y = int(y)
        self.radius = 0.0
        self.max_radius = 4.0
        self.growth = 0.4
        self.timer = 0
        self.active = True
        self.color = color
        self.phase = 0 # 0: Growing, 1: Fading

    def update(self):
        self.timer += 1
        if self.phase == 0:
            self.radius += self.growth
            if self.radius >= self.max_radius:
                self.phase = 1
        else:
            self.radius -= self.growth * 0.5
            if self.radius <= 0:
                self.active = False

class Game:
    def __init__(self, stdscr):
        self.stdscr = stdscr
        self.setup_curses()
        
        self.width = 80
        self.height = 25
        self.reset_game()
        
    def setup_curses(self):
        h, w = self.stdscr.getmaxyx()
        if h < 25 or w < 80:
            curses.endwin()
            print(f"Error: Terminal size too small ({w}x{h}). Need at least 80x25.")
            os._exit(1)
            
        curses.curs_set(0)
        curses.start_color()
        curses.use_default_colors()
        self.stdscr.nodelay(1)
        self.stdscr.timeout(16) # ~60 FPS
        
        # Init colors
        curses.init_pair(Colors.ENEMY, curses.COLOR_RED, -1)
        curses.init_pair(Colors.PLAYER, curses.COLOR_WHITE, -1)
        curses.init_pair(Colors.EXPLOSION, curses.COLOR_YELLOW, -1)
        curses.init_pair(Colors.CITY, curses.COLOR_GREEN, -1)
        curses.init_pair(Colors.BASE, curses.COLOR_CYAN, -1)
        curses.init_pair(Colors.CURSOR, curses.COLOR_BLUE, -1)
        curses.init_pair(Colors.TRAIL, curses.COLOR_MAGENTA, -1)
        curses.init_pair(Colors.HUD, curses.COLOR_WHITE, curses.COLOR_BLUE)
        curses.init_pair(Colors.ALERT, curses.COLOR_RED, curses.COLOR_WHITE)
        curses.init_pair(Colors.SUCCESS, curses.COLOR_GREEN, -1)

    def reset_game(self):
        self.score = 0
        self.wave = 1
        self.cities = [(10, True), (20, True), (30, True), (50, True), (60, True), (70, True)]
        self.bases = [
            {'x': 5, 'ammo': 15, 'active': True, 'cooldown': 0},
            {'x': 40, 'ammo': 15, 'active': True, 'cooldown': 0},
            {'x': 75, 'ammo': 15, 'active': True, 'cooldown': 0}
        ]
        self.enemies = []
        self.players = []
        self.explosions = []
        self.cursor_x = 40
        self.cursor_y = 10
        self.ammo_types = ["Normal", "Fast", "Slow"]
        self.ammo_idx = 0
        self.wave_missiles_left = 10
        self.wave_spawn_timer = 0
        self.game_over = False
        self.paused = False
        self.track_mode = False
        self.shake_timer = 0
        self.satellites = []
        self.sat_spawn_timer = random.randint(300, 600)
        self.fuel = 40 
        self.reload_timer = 0
        self.space_held_time = 0
        self.age = 0

    def load_high_scores(self):
        if not os.path.exists(HIGH_SCORE_FILE):
            return []
        try:
            with open(HIGH_SCORE_FILE, 'r') as f:
                scores = []
                for line in f:
                    parts = line.strip().split()
                    if len(parts) >= 3:
                        scores.append({'name': parts[0], 'wave': int(parts[1].replace('Wave', '')), 'score': int(parts[2])})
                return sorted(scores, key=lambda x: x['score'], reverse=True)[:10]
        except:
            return []

    def save_high_score(self, name):
        scores = self.load_high_scores()
        scores.append({'name': name, 'wave': self.wave, 'score': self.score})
        scores = sorted(scores, key=lambda x: x['score'], reverse=True)[:10]
        with open(HIGH_SCORE_FILE, 'w') as f:
            for s in scores:
                f.write(f"{s['name']} Wave{s['wave']} {s['score']}\n")

    def handle_input(self):
        key = self.stdscr.getch()
        if key == -1: return
        
        if key == ord('q'):
            self.game_over = True
            return # Exit loop immediately
        if key == ord('p'): self.paused = not self.paused
        if key == ord('t'): self.track_mode = not self.track_mode
        if key == 9: # Tab
            self.ammo_idx = (self.ammo_idx + 1) % 3
        if key == ord('r'):
            if self.reload_timer == 0:
                self.reload_timer = 600 # 10s at 60fps
                for b in self.bases:
                    if b['active']: b['ammo'] = 15
        
        # Cursor Movement (Increased for responsiveness)
        step = 2
        if key in [curses.KEY_LEFT, ord('h')]: self.cursor_x = max(0, self.cursor_x - step)
        elif key in [curses.KEY_RIGHT, ord('l')]: self.cursor_x = min(self.width - 1, self.cursor_x + step)
        elif key in [curses.KEY_UP, ord('k')]: self.cursor_y = max(2, self.cursor_y - step)
        elif key in [curses.KEY_DOWN, ord('j')]: self.cursor_y = min(22, self.cursor_y + step)
        
        # Firing
        if key == ord(' '):
            self.fire_missile()
            self.space_held_time += 1
        else:
            self.space_held_time = 0
            
        # Fast fire handle (1/sec = every 60 frames)
        if self.space_held_time > 1 and self.space_held_time % 30 == 0:
            self.fire_missile()

    def fire_missile(self, target_x=None, target_y=None):
        if self.fuel <= 0: return
        tx = target_x if target_x is not None else self.cursor_x
        ty = target_y if target_y is not None else self.cursor_y

        # Find nearest active base with ammo
        best_base = None
        min_dist = 999
        for b in self.bases:
            if b['active'] and b['ammo'] > 0 and b['cooldown'] <= 0:
                dist = abs(b['x'] - tx)
                if dist < min_dist:
                    min_dist = dist
                    best_base = b
        
        if best_base:
            speed = 1.0 # Constant high speed for player reflection
            m = Missile(best_base['x'], 23, tx, ty, speed, False, self.ammo_types[self.ammo_idx])
            self.players.append(m)
            best_base['ammo'] -= 1
            best_base['cooldown'] = 5
            self.fuel -= 1

    def spawn_enemy(self):
        if self.wave_missiles_left <= 0: return
        
        self.wave_spawn_timer -= 1
        if self.wave_spawn_timer <= 0:
            count = 1
            if self.wave >= 10 and random.random() < 0.3: count = random.randint(2, 4) # Salvos
            
            for _ in range(count):
                start_x = random.randint(0, self.width - 1)
                targets = [c[0] for c in self.cities if c[1]] + [b['x'] for b in self.bases if b['active']]
                if not targets: targets = [40]
                target_x = random.choice(targets)
                
                speed = 0.15 # Constant slow speed for enemy falling objects
                m = Missile(start_x, 0, target_x, 23, speed, True)
                
                # Splitter probability
                if self.wave >= 5 and random.random() < (0.1 + min(0.5, self.wave * 0.02)):
                    m.is_splitter = True
                    m.split_timer = random.randint(40, 80)
                
                self.enemies.append(m)
                self.wave_missiles_left -= 1
            
            self.wave_spawn_timer = max(15, 70 - (self.wave * 4))
            
        # Spawn Satellites (Horizontally flying bonus targets)
        self.sat_spawn_timer -= 1
        if self.sat_spawn_timer <= 0:
            side = random.choice([-1, 1])
            start_x = -5 if side == 1 else 85
            vx = 0.2 * side
            self.satellites.append({'x': start_x, 'y': random.randint(3, 8), 'vx': vx})
            self.sat_spawn_timer = random.randint(400, 800)

    def update_physics(self):
        if self.paused: return

        # Auto-target Mode (T key)
        if self.track_mode and self.age % 10 == 0:
            self.auto_target()

        # Update Missiles
        for m in self.enemies[:]:
            if m.update():
                self.explosions.append(Explosion(m.x, m.y, Colors.ENEMY))
                if m.y >= 23:
                    self.check_ground_hit(m.x)
            
            if m.active and m.is_splitter:
                m.split_timer -= 1
                if m.split_timer == 0:
                    for offset in [-10, 10]:
                        child = Missile(m.x, m.y, m.target_x + offset, 23, 0.15, True)
                        self.enemies.append(child)
                    m.is_splitter = False

            if not m.active:
                if m in self.enemies: self.enemies.remove(m)

        for m in self.players[:]:
            if m.update(gravity=0.0): # Player missiles have no gravity (high tech)
                self.explosions.append(Explosion(m.x, m.y, Colors.PLAYER))
            if not m.active:
                if m in self.players: self.players.remove(m)

        # Update Explosions
        for e in self.explosions[:]:
            e.update()
            # Collision Detection: Explosions vs Enemy Missiles
            for m in self.enemies[:]:
                dist = math.sqrt((m.x - e.x)**2 + (m.y - e.y)**2)
                if dist <= e.radius:
                    m.active = False
                    self.explosions.append(Explosion(m.x, m.y, Colors.EXPLOSION))
                    self.score += int(25 * (23 - m.y))
                    self.shake_timer = 5
            
            if not e.active:
                self.explosions.remove(e)

        # Update Satellites
        for s in self.satellites[:]:
            s['x'] += s['vx']
            # Collision with explosions
            for e in self.explosions:
                if math.sqrt((s['x'] - e.x)**2 + (s['y'] - e.y)**2) <= e.radius:
                    self.score += 1000 # Big bonus!
                    self.explosions.append(Explosion(s['x'], s['y'], Colors.SUCCESS))
                    self.satellites.remove(s)
                    break
            if s['x'] < -10 or s['x'] > 90:
                if s in self.satellites: self.satellites.remove(s)

        # Update Cooldowns
        for b in self.bases:
            if b['cooldown'] > 0: b['cooldown'] -= 1
        if self.reload_timer > 0: self.reload_timer -= 1
        if self.shake_timer > 0: self.shake_timer -= 1

        # Check wave end
        if self.wave_missiles_left <= 0 and not self.enemies and not self.explosions:
            self.start_next_wave()

    def check_ground_hit(self, x):
        # Check bases
        for b in self.bases:
            if b['active'] and abs(x - b['x']) < 4:
                b['active'] = False
                self.explosions.append(Explosion(b['x'], 23, Colors.ENEMY))
                self.shake_timer = 15
                return
        # Check cities
        for i, (cx, alive) in enumerate(self.cities):
            if alive and abs(x - cx) < 3:
                self.cities[i] = (cx, False)
                self.explosions.append(Explosion(cx, 23, Colors.ENEMY))
                self.shake_timer = 15
                return

    def start_next_wave(self):
        # Bonus calculation
        cities_left = sum(1 for c in self.cities if c[1])
        if cities_left == 0:
            self.game_over = True
            return

        self.score += cities_left * 5000
        self.wave += 1
        self.wave_missiles_left = 5 + (self.wave * 3)
        self.fuel = 40
        self.reload_timer = 0
        for b in self.bases:
            if b['active']: b['ammo'] = 15
        
        # Level transition message
        self.draw()
        msg = f" WAVE {self.wave} STARTING! "
        self.stdscr.addstr(12, 40 - len(msg)//2, msg, curses.A_BOLD | curses.color_pair(Colors.HUD))
        self.stdscr.refresh()
        time.sleep(1.5)

    def auto_target(self):
        # Predict intercept for nearest enemy
        best_enemy = None
        min_y = 0
        for e in self.enemies:
            if e.y > min_y: # Target highest/closest-to-ground missiles first
                min_y = e.y
                best_enemy = e
        
        if best_enemy:
            # Simple lead prediction: intercept in 15 frames
            px = best_enemy.x + best_enemy.vx * 15
            py = best_enemy.y + best_enemy.vy * 15
            self.fire_missile(px, py)

    def draw(self):
        self.age = getattr(self, 'age', 0) + 1
        offset_x = 0
        offset_y = 0
        if self.shake_timer > 0:
            offset_x = random.randint(-1, 1)
            offset_y = random.randint(-1, 1)

        self.stdscr.clear()
        
        # HUD bar
        self.stdscr.attron(curses.color_pair(Colors.HUD))
        hud = f" SCORE:{self.score:07}  WAVE:{self.wave}  FUEL:{self.fuel:02}  CITIES:{sum(1 for c in self.cities if c[1])}/6"
        try:
            self.stdscr.addstr(0, 0, hud.center(79), curses.color_pair(Colors.HUD))
        except: pass
        self.stdscr.attroff(curses.color_pair(Colors.HUD))

        # Ground
        try:
            self.stdscr.addstr(23 + offset_y, 0, "▒" * 79, curses.color_pair(Colors.SUCCESS))
        except: pass

        # Cities & Bases
        for cx, alive in self.cities:
            if alive:
                self.stdscr.addstr(23 + offset_y, cx + offset_x, "▄▄▄▄", curses.color_pair(Colors.CITY))
                self.stdscr.addstr(22 + offset_y, cx + offset_x + 1, "🏠", curses.color_pair(Colors.CITY))

        for b in self.bases:
            if b['active']:
                color = Colors.BASE if b['ammo'] > 0 else Colors.ALERT
                self.stdscr.addstr(23 + offset_y, b['x'] - 2 + offset_x, "▄█▄", curses.color_pair(color))
                self.stdscr.addstr(22 + offset_y, b['x'] - 1 + offset_x, f"{b['ammo']:02}", curses.color_pair(color) | curses.A_BOLD)

        # Satellites
        for s in self.satellites:
            if 0 <= s['x'] < 79:
                self.stdscr.addstr(int(s['y']), int(s['x']), "🛰️", curses.color_pair(Colors.SUCCESS) | curses.A_BOLD)

        # Traces & Missiles
        try:
            for m in self.enemies:
                for tx, ty in m.trail:
                    if 1 <= ty < 23 and 0 <= tx < 80:
                        self.stdscr.addstr(ty, tx, "·", curses.color_pair(Colors.TRAIL))
                if 0 <= m.y < 23 and 0 <= m.x < 80:
                    char = "☄" if m.is_splitter else "▾"
                    self.stdscr.addstr(int(m.y), int(m.x), char, curses.color_pair(Colors.ENEMY) | curses.A_BOLD)
        except: pass

        try:
            for m in self.players:
                for tx, ty in m.trail:
                    if 1 <= ty < 23 and 0 <= tx < 80:
                        char = "⁃" if m.ammo_type == "Normal" else ("~" if m.ammo_type == "Slow" else "-")
                        self.stdscr.addstr(ty, tx, char, curses.color_pair(Colors.TRAIL))
                if 0 <= int(m.y) < 23 and 0 <= int(m.x) < 79:
                    self.stdscr.addstr(int(m.y), int(m.x), "●", curses.color_pair(Colors.PLAYER))
        except: pass

        # Explosions
        try:
            for e in self.explosions:
                rad = int(e.radius)
                chars = [" ", "░", "▒", "▓", "█"]
                if e.color == Colors.ENEMY: chars = [" ", "!", "*", "#", "X"]
                
                for dy in range(-rad, rad + 1):
                    for dx in range(-rad, rad + 1):
                        if dx*dx + dy*dy <= rad*rad:
                            py, px = e.y + dy, e.x + dx
                            if 1 <= py < 23 and 0 <= px < 80:
                                ci = min(len(chars)-1, int((e.radius / e.max_radius) * len(chars)))
                                self.stdscr.addstr(py, px, chars[ci], curses.color_pair(e.color))
        except: pass

        # Cursor
        cursor_color = Colors.CURSOR if not self.track_mode else Colors.TRAIL
        self.stdscr.attron(curses.color_pair(cursor_color) | curses.A_BOLD)
        self.stdscr.addstr(self.cursor_y, self.cursor_x, "┼")
        self.stdscr.attroff(curses.color_pair(cursor_color) | curses.A_BOLD)

        # Footer
        footer = f" [H/J/K/L] Target  [SPACE] Fire  [TAB] Ammo  [T] Track  [R] Reload  [Q] Quit"
        try:
            self.stdscr.addstr(24, 0, footer.center(79), curses.color_pair(Colors.HUD))
        except: pass

        if self.paused:
            p_msg = " [ GAME PAUSED ] "
            dim_y, dim_x = 12, 40 - len(p_msg)//2
            self.stdscr.addstr(dim_y - 1, dim_x - 2, "╔" + "═"*(len(p_msg)+2) + "╗", curses.A_BOLD)
            self.stdscr.addstr(dim_y, dim_x - 2, "║" + p_msg.center(len(p_msg)+2) + "║", curses.A_REVERSE | curses.A_BOLD)
            self.stdscr.addstr(dim_y + 1, dim_x - 2, "╚" + "═"*(len(p_msg)+2) + "╝", curses.A_BOLD)
            self.stdscr.addstr(dim_y + 2, dim_x - 5, " Press [P] to Resume ", curses.A_DIM)
        
        self.stdscr.refresh()

    def run(self):
        while not self.game_over:
            self.handle_input()
            if not self.paused:
                self.update_physics()
                self.spawn_enemy()
            self.draw()
            
        # Final cleanup for Game Over
        if sum(1 for c in self.cities if c[1]) == 0:
            self.show_game_over()
        
        # Immediate exit logic

    def show_game_over(self):
        self.stdscr.clear()
        self.stdscr.addstr(10, 30, " G A M E   O V E R ", curses.color_pair(Colors.ALERT) | curses.A_BOLD)
        self.stdscr.addstr(14, 20, "ENTER INITIALS (3 CHARS) OR 'Q' TO QUIT: ", curses.color_pair(Colors.PLAYER))
        self.stdscr.refresh()
        
        curses.echo()
        curses.curs_set(1)
        raw = self.stdscr.getstr(14, 55, 3).decode('utf-8').upper()
        if raw == "Q" or not raw: 
            curses.endwin()
            os._exit(0)
        initials = raw
        
        self.save_high_score(initials)
        self.show_high_scores()

    def show_high_scores(self):
        self.stdscr.clear()
        self.stdscr.addstr(5, 30, " TOP 10 DEFENDERS ", curses.color_pair(Colors.SUCCESS) | curses.A_BOLD)
        scores = self.load_high_scores()
        for i, s in enumerate(scores):
            self.stdscr.addstr(7 + i, 25, f"{i+1}. {s['name']} - Wave {s['wave']} - {s['score']}", curses.color_pair(Colors.PLAYER))
        
        self.stdscr.addstr(20, 28, "PRESS ANY KEY TO EXIT", curses.A_BLINK)
        self.stdscr.refresh()
        self.stdscr.nodelay(0)
        self.stdscr.getch()

    def show_intro(self):
        self.stdscr.clear()
        lines = INTRO_ART.split('\n')
        for i, line in enumerate(lines):
            try:
                self.stdscr.addstr(5 + i, 40 - len(line)//2, line, curses.color_pair(Colors.ENEMY) | curses.A_BOLD)
            except: pass
        
        self.stdscr.addstr(20, 30, "PRESS SPACE TO DEFEND EARTH", curses.A_BLINK | curses.color_pair(Colors.SUCCESS))
        self.stdscr.refresh()
        
        while True:
            k = self.stdscr.getch()
            if k == ord(' '): break
            if k == ord('q'): 
                curses.endwin()
                print("\nMission Aborted. Earth is on its own.")
                os._exit(0)
            time.sleep(0.01)

def main(stdscr):
    game = Game(stdscr)
    game.show_intro()
    game.run()

if __name__ == "__main__":
    try:
        curses.wrapper(main)
    except KeyboardInterrupt:
        pass
    print("Mission Accomplished. Earth status: Saved (Mostly).")
