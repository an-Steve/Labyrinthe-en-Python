import pygame
import random
import sys
from collections import deque

# ─── Config ───────────────────────────────────
COLS, ROWS     = 20, 15
CELL_W, CELL_H = 36, 36
MARGIN_TOP     = 70
WIDTH          = COLS * CELL_W
HEIGHT         = ROWS * CELL_H + MARGIN_TOP

NUM_ENEMIES     = 4
LIVES           = 3
ACTIVATION_DIST = 6
PATROL_DIST     = 3
ENEMY_STEP_MS   = 700

POWERUP_SPAWN_S  = 30    # secondes avant apparition de l'étoile
INVINCIBLE_MS    = 8000  # durée invincibilité en ms
SPAWN_RADIUS     = 4     # cases autour du joueur pour spawn du powerup

# ─── Couleurs ─────────────────────────────────
BG          = (12, 12, 18)
WALL        = (70, 72, 95)
EXIT_CLR    = (29, 158, 117)
PLAYER_CLR  = (55, 138, 221)
PLAYER_INV  = (255, 210, 50)   # doré quand invincible
ENEMY_IDLE  = (140, 80, 180)
ENEMY_HUNT  = (220, 60,  60)
ENEMY_FLEE  = (60, 180, 240)   # bleu = fuit le joueur invincible
ENEMY_EYE   = (255, 220, 80)
PATH_CLR    = (239, 159, 39)
STAR_CLR    = (255, 210, 50)
STAR_GLOW   = (255, 240, 120)
WHITE       = (255, 255, 255)
GRAY        = (110, 112, 135)
GREEN       = (80, 220, 120)
GOLD        = (255, 200, 50)
RED         = (220, 60,  60)
HEART_CLR   = (220, 60,  90)
TIMER_OK    = (80, 220, 120)
TIMER_WARN  = (239, 159, 39)
TIMER_HOT   = (220, 60,  60)

pygame.init()
screen  = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Labyrinthe — Evitez les ennemis !")
clock   = pygame.time.Clock()
font_sm = pygame.font.SysFont("monospace", 13)
font_md = pygame.font.SysFont("monospace", 17, bold=True)
font_lg = pygame.font.SysFont("monospace", 21, bold=True)


# ─── Génération labyrinthe DFS ────────────────
def generate_maze():
    walls_h = [[True]*COLS for _ in range(ROWS+1)]
    walls_v = [[True]*(COLS+1) for _ in range(ROWS)]
    visited = [[False]*COLS for _ in range(ROWS)]
    sys.setrecursionlimit(10000)

    def carve(c, r):
        visited[r][c] = True
        dirs = [(0,-1),(0,1),(-1,0),(1,0)]
        random.shuffle(dirs)
        for dc, dr in dirs:
            nc, nr = c+dc, r+dr
            if 0 <= nc < COLS and 0 <= nr < ROWS and not visited[nr][nc]:
                if   dc ==  1: walls_v[r][nc] = False
                elif dc == -1: walls_v[r][c]  = False
                elif dr ==  1: walls_h[nr][c] = False
                elif dr == -1: walls_h[r][c]  = False
                carve(nc, nr)

    carve(0, 0)
    return walls_h, walls_v


# ─── BFS utilitaires ──────────────────────────
DIRS = [(0,-1),(0,1),(-1,0),(1,0)]

def passable(wh, wv, c, r, dc, dr):
    nc, nr = c+dc, r+dr
    if not (0 <= nc < COLS and 0 <= nr < ROWS): return False
    if dc ==  1 and wv[r][nc]: return False
    if dc == -1 and wv[r][c]:  return False
    if dr ==  1 and wh[nr][c]: return False
    if dr == -1 and wh[r][c]:  return False
    return True

def bfs_path(wh, wv, start, end):
    if start == end:
        return [start]
    sc, sr = start
    prev = [[None]*COLS for _ in range(ROWS)]
    seen = [[False]*COLS for _ in range(ROWS)]
    seen[sr][sc] = True
    q = deque([(sc, sr)])
    while q:
        c, r = q.popleft()
        if (c, r) == end: break
        for dc, dr in DIRS:
            if passable(wh, wv, c, r, dc, dr):
                nc, nr = c+dc, r+dr
                if not seen[nr][nc]:
                    seen[nr][nc] = True
                    prev[nr][nc] = (c, r)
                    q.append((nc, nr))
    ec, er = end
    if not seen[er][ec]: return []
    path, cur = [], end
    while cur:
        path.append(cur)
        x, y = cur
        cur = prev[y][x]
    path.reverse()
    return path

def bfs_dist_grid(wh, wv, start):
    sc, sr = start
    dist = [[-1]*COLS for _ in range(ROWS)]
    dist[sr][sc] = 0
    q = deque([(sc, sr)])
    while q:
        c, r = q.popleft()
        for dc, dr in DIRS:
            if passable(wh, wv, c, r, dc, dr):
                nc, nr = c+dc, r+dr
                if dist[nr][nc] == -1:
                    dist[nr][nc] = dist[r][c]+1
                    q.append((nc, nr))
    return dist

def bfs_distance(wh, wv, a, b):
    d = bfs_dist_grid(wh, wv, a)
    x, y = b
    return d[y][x]

def reachable_within(wh, wv, origin, radius):
    oc, or_ = origin
    dist = [[-1]*COLS for _ in range(ROWS)]
    dist[or_][oc] = 0
    q = deque([(oc, or_)])
    cells = [(oc, or_)]
    while q:
        c, r = q.popleft()
        if dist[r][c] >= radius: continue
        for dc, dr in DIRS:
            if passable(wh, wv, c, r, dc, dr):
                nc, nr = c+dc, r+dr
                if dist[nr][nc] == -1:
                    dist[nr][nc] = dist[r][c]+1
                    cells.append((nc, nr))
                    q.append((nc, nr))
    return cells


# ─── Ennemi ───────────────────────────────────
class Enemy:
    def __init__(self, c, r, wh, wv):
        self.pos    = [c, r]
        self.anchor = (c, r)
        self.zone   = reachable_within(wh, wv, (c, r), PATROL_DIST)
        self.hunting = False
        self.fleeing = False
        self.patrol_target = (c, r)
        self._pick_patrol_target()

    def _pick_patrol_target(self):
        choices = [z for z in self.zone if tuple(z) != tuple(self.pos)]
        if choices:
            self.patrol_target = random.choice(choices)

    def dist_to_player(self, wh, wv, player):
        return bfs_distance(wh, wv, tuple(self.pos), tuple(player))

    def step(self, wh, wv, player, invincible):
        d = self.dist_to_player(wh, wv, player)

        if invincible:
            # Fuite : s'éloigne du joueur
            self.fleeing = True
            self.hunting = False
            # Cherche la case voisine la plus loin du joueur
            best, best_d = None, -1
            for dc, dr in DIRS:
                if passable(wh, wv, self.pos[0], self.pos[1], dc, dr):
                    nc, nr = self.pos[0]+dc, self.pos[1]+dr
                    nd = bfs_distance(wh, wv, (nc, nr), tuple(player))
                    if nd > best_d:
                        best_d, best = nd, [nc, nr]
            if best:
                self.pos = best
        else:
            self.fleeing = False
            self.hunting = (d <= ACTIVATION_DIST)
            if self.hunting:
                path = bfs_path(wh, wv, tuple(self.pos), tuple(player))
                if len(path) >= 2:
                    self.pos = list(path[1])
            else:
                if tuple(self.pos) == self.patrol_target:
                    self._pick_patrol_target()
                path = bfs_path(wh, wv, tuple(self.pos), self.patrol_target)
                if len(path) >= 2:
                    self.pos = list(path[1])
                elif len(path) == 1:
                    self._pick_patrol_target()

    def draw(self, surface, tick):
        c, r = self.pos
        cx = c*CELL_W + CELL_W//2
        cy = MARGIN_TOP + r*CELL_H + CELL_H//2
        rad = min(CELL_W, CELL_H)//2 - 4

        if self.fleeing:
            color  = ENEMY_FLEE
            border = (120, 210, 255)
        elif self.hunting:
            color  = ENEMY_HUNT
            border = (255, 110, 110)
        else:
            color  = ENEMY_IDLE
            border = (190, 130, 220)

        pygame.draw.circle(surface, color, (cx, cy), rad)
        pygame.draw.circle(surface, border, (cx, cy), rad, 2)

        blink = (tick // 30) % 6 != 0
        eye_off = rad // 3
        for ex in [cx - eye_off, cx + eye_off]:
            if blink:
                pygame.draw.circle(surface, ENEMY_EYE, (ex, cy-3), 4)
                pygame.draw.circle(surface, (40,10,10), (ex, cy-3), 2)
            else:
                pygame.draw.line(surface, ENEMY_EYE, (ex-4, cy-3), (ex+4, cy-3), 2)

        if self.hunting and not self.fleeing:
            s = font_sm.render("!", True, GOLD)
            surface.blit(s, (cx - s.get_width()//2, cy - rad - 14))
        if self.fleeing:
            s = font_sm.render("~", True, (120, 210, 255))
            surface.blit(s, (cx - s.get_width()//2, cy - rad - 14))


# ─── Étoile power-up ──────────────────────────
def draw_star(surface, cx, cy, r, color, tick):
    """Dessine une étoile à 5 branches animée."""
    import math
    pulse = 1.0 + 0.15 * math.sin(tick * 0.12)
    R = r * pulse
    r2 = R * 0.45
    pts = []
    for i in range(10):
        angle = math.pi/2 + i * math.pi/5
        radius = R if i % 2 == 0 else r2
        pts.append((cx + radius*math.cos(angle), cy - radius*math.sin(angle)))
    # halo
    glow_surf = pygame.Surface((int(R*4), int(R*4)), pygame.SRCALPHA)
    pygame.draw.circle(glow_surf, (*STAR_GLOW, 40),
                       (int(R*2), int(R*2)), int(R*1.6))
    surface.blit(glow_surf, (int(cx - R*2), int(cy - R*2)))
    pygame.draw.polygon(surface, color, pts)
    pygame.draw.polygon(surface, WHITE, pts, 1)


# ─── HUD ──────────────────────────────────────
def draw_hearts(lives):
    for i in range(LIVES):
        col = HEART_CLR if i < lives else (40, 40, 55)
        hx = WIDTH - (LIVES - i)*24 - 6
        hy = 8
        pygame.draw.circle(screen, col, (hx-4, hy+5), 5)
        pygame.draw.circle(screen, col, (hx+4, hy+5), 5)
        pygame.draw.polygon(screen, col, [(hx-9,hy+8),(hx+9,hy+8),(hx,hy+18)])

def draw_timer(elapsed_s, powerup_active, invincible_ms_left):
    """Barre de timer en haut à gauche."""
    # Timer principal
    secs = int(elapsed_s)
    if invincible_ms_left > 0:
        label = f"INVINCIBLE  {invincible_ms_left//1000 + 1}s"
        col   = GOLD
    elif powerup_active:
        label = f"Temps: {secs}s  [etoile sur la carte!]"
        col   = STAR_CLR
    else:
        remaining = POWERUP_SPAWN_S - secs
        label = f"Temps: {secs}s  (etoile dans {remaining}s)"
        col   = TIMER_OK if remaining > 15 else (TIMER_WARN if remaining > 5 else TIMER_HOT)

    surf = font_sm.render(label, True, col)
    screen.blit(surf, (10, 52))

    # Barre de progression vers l'étoile
    if not powerup_active and invincible_ms_left <= 0:
        bar_w = 160
        bar_x, bar_y = 10, 63
        progress = min(elapsed_s / POWERUP_SPAWN_S, 1.0)
        pygame.draw.rect(screen, (40,40,55), (bar_x, bar_y, bar_w, 4), border_radius=2)
        pygame.draw.rect(screen, col, (bar_x, bar_y, int(bar_w*progress), 4), border_radius=2)

def overlay(msg, color):
    surf = font_lg.render(msg, True, color)
    rx = WIDTH//2 - surf.get_width()//2
    ry = MARGIN_TOP + (HEIGHT-MARGIN_TOP)//2 - surf.get_height()//2
    bg = surf.get_rect(topleft=(rx-12, ry-8)).inflate(24, 16)
    pygame.draw.rect(screen, (8,8,14), bg, border_radius=8)
    pygame.draw.rect(screen, color, bg, 2, border_radius=8)
    screen.blit(surf, (rx, ry))


# ─── Dessin principal ─────────────────────────
def draw_game(g, tick):
    wh, wv = g["walls_h"], g["walls_v"]
    invincible = g["invincible_ms"] > 0
    screen.fill(BG)

    # Flash doré quand invincible
    if invincible and (tick // 8) % 2 == 0:
        flash = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        flash.fill((255, 210, 50, 12))
        screen.blit(flash, (0, 0))

    # HUD
    screen.blit(font_md.render("LABYRINTHE", True, WHITE), (10, 10))
    screen.blit(font_sm.render(
        f"Pas: {g['steps']}   Optimal: {g['shortest']}", True, GRAY), (10, 34))
    draw_timer(g["elapsed_ms"] / 1000, g["powerup_pos"] is not None, g["invincible_ms"])
    draw_hearts(g["lives"])

    # Légende
    pygame.draw.circle(screen, ENEMY_IDLE, (WIDTH-155, 18), 5)
    screen.blit(font_sm.render("patrouille", True, GRAY), (WIDTH-146, 12))
    pygame.draw.circle(screen, ENEMY_HUNT, (WIDTH-155, 34), 5)
    screen.blit(font_sm.render("chasse", True, RED), (WIDTH-146, 28))
    pygame.draw.circle(screen, ENEMY_FLEE, (WIDTH-155, 50), 5)
    screen.blit(font_sm.render("fuit!", True, ENEMY_FLEE), (WIDTH-146, 44))

    # Chemin BFS
    if g["show_path"] and g["path"]:
        ps = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
        ps.fill((*PATH_CLR, 70))
        for pc, pr in g["path"][1:-1]:
            screen.blit(ps, (pc*CELL_W, MARGIN_TOP+pr*CELL_H))

    # Zones de patrouille
    zs = pygame.Surface((CELL_W, CELL_H), pygame.SRCALPHA)
    zs.fill((140, 80, 180, 18))
    for e in g["enemies"]:
        if not e.hunting and not e.fleeing:
            for zc, zr in e.zone:
                screen.blit(zs, (zc*CELL_W, MARGIN_TOP+zr*CELL_H))

    # Sortie
    ec, er = COLS-1, ROWS-1
    er_rect = pygame.Rect(ec*CELL_W, MARGIN_TOP+er*CELL_H, CELL_W, CELL_H)
    pygame.draw.rect(screen, (*EXIT_CLR, 50), er_rect, border_radius=4)
    pygame.draw.rect(screen, EXIT_CLR, er_rect, 2, border_radius=4)
    lbl = font_md.render("*", True, EXIT_CLR)
    screen.blit(lbl, lbl.get_rect(center=er_rect.center))

    # Murs
    for row in range(ROWS+1):
        for col in range(COLS):
            if wh[row][col]:
                pygame.draw.line(screen, WALL,
                    (col*CELL_W, MARGIN_TOP+row*CELL_H),
                    ((col+1)*CELL_W, MARGIN_TOP+row*CELL_H), 2)
    for row in range(ROWS):
        for col in range(COLS+1):
            if wv[row][col]:
                pygame.draw.line(screen, WALL,
                    (col*CELL_W, MARGIN_TOP+row*CELL_H),
                    (col*CELL_W, MARGIN_TOP+(row+1)*CELL_H), 2)

    # Power-up étoile
    if g["powerup_pos"] and not invincible:
        pc2, pr2 = g["powerup_pos"]
        scx = pc2*CELL_W + CELL_W//2
        scy = MARGIN_TOP + pr2*CELL_H + CELL_H//2
        draw_star(screen, scx, scy, 10, STAR_CLR, tick)

    # Ennemis
    for e in g["enemies"]:
        e.draw(screen, tick)

    # Joueur
    pc, pr = g["player"]
    cx = pc*CELL_W + CELL_W//2
    cy = MARGIN_TOP + pr*CELL_H + CELL_H//2
    rad = min(CELL_W, CELL_H)//2 - 4

    pcol = PLAYER_INV if invincible else PLAYER_CLR
    pygame.draw.circle(screen, pcol, (cx, cy), rad)
    if invincible:
        # halo doré pulsé
        halo_r = rad + 4 + (tick % 6)
        halo_s = pygame.Surface((halo_r*2+4, halo_r*2+4), pygame.SRCALPHA)
        pygame.draw.circle(halo_s, (255,210,50,60), (halo_r+2, halo_r+2), halo_r)
        screen.blit(halo_s, (cx-halo_r-2, cy-halo_r-2))
    pygame.draw.circle(screen, WHITE, (cx, cy), rad, 2)
    eye_col = (20,80,160) if not invincible else (180,100,0)
    for ex in [cx-4, cx+4]:
        pygame.draw.circle(screen, WHITE, (ex, cy-3), 3)
        pygame.draw.circle(screen, eye_col, (ex, cy-3), 2)

    # Overlays
    state = g["state"]
    if state == "dead":
        overlay(f"Touche!  Vies: {g['lives']}  — appuyez pour continuer", RED)
    elif state == "gameover":
        overlay("GAME OVER  —  [N] pour rejouer", RED)
    elif state == "won":
        s, opt = g["steps"], g["shortest"]
        if s == opt:
            overlay(f"Parfait! {s} pas — chemin optimal!", GOLD)
        else:
            overlay(f"Sorti en {s} pas!  (optimal: {opt})", GREEN)

    pygame.display.flip()


# ─── Spawn power-up ───────────────────────────
def spawn_powerup(wh, wv, player):
    """Spawn l'étoile dans un rayon de SPAWN_RADIUS cases du joueur."""
    zone = reachable_within(wh, wv, tuple(player), SPAWN_RADIUS)
    candidates = [
        (c, r) for c, r in zone
        if (c, r) != tuple(player) and (c, r) != (COLS-1, ROWS-1)
    ]
    if candidates:
        return random.choice(candidates)
    return (player[0], max(0, player[1]-1))


# ─── Spawn ennemis ────────────────────────────
def _quadrant_anchors():
    return [
        (COLS//4,       ROWS//4),
        (3*COLS//4,     ROWS//4),
        (COLS//4,       3*ROWS//4),
        (3*COLS//4 - 1, 3*ROWS//4 - 1),
    ]

def spawn_enemies(wh, wv):
    anchors = _quadrant_anchors()
    enemies = []
    for ac, ar in anchors[:NUM_ENEMIES]:
        candidates = sorted(
            [(c, r) for r in range(ROWS) for c in range(COLS)
             if (c, r) not in [(0,0),(COLS-1,ROWS-1)]],
            key=lambda p: abs(p[0]-ac)+abs(p[1]-ar)
        )
        ec2, er2 = candidates[0]
        enemies.append(Enemy(ec2, er2, wh, wv))
    return enemies


# ─── Nouvelle partie ──────────────────────────
def new_game():
    wh, wv = generate_maze()
    player = [0, 0]
    path   = bfs_path(wh, wv, (0,0), (COLS-1, ROWS-1))
    return {
        "walls_h": wh, "walls_v": wv,
        "path": path, "player": player,
        "enemies": spawn_enemies(wh, wv),
        "steps": 0, "shortest": len(path)-1,
        "show_path": False, "lives": LIVES,
        "state": "playing",
        "enemy_timer": 0,
        "dead_timer":  0,
        "elapsed_ms":  0,        # timer de jeu
        "powerup_pos": None,     # case de l'étoile (None = pas encore apparu)
        "invincible_ms": 0,      # ms d'invincibilité restantes
    }

def handle_hit(g):
    g["lives"] -= 1
    if g["lives"] <= 0:
        g["state"] = "gameover"
    else:
        g["state"] = "dead"
        g["dead_timer"] = 0
        g["player"] = [0, 0]
    return g

def check_collision(g):
    if g["invincible_ms"] > 0:
        return g   # invincible, pas de dégâts
    for e in g["enemies"]:
        if e.pos == g["player"]:
            return handle_hit(g)
    return g

def check_powerup(g):
    if g["powerup_pos"] and list(g["powerup_pos"]) == g["player"]:
        g["powerup_pos"]   = None
        g["invincible_ms"] = INVINCIBLE_MS
    return g


# ─── Boucle principale ────────────────────────
def main():
    g    = new_game()
    tick = 0

    running = True
    while running:
        dt   = clock.tick(60)
        tick += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_n:
                    g = new_game()

                elif event.key == pygame.K_h:
                    g["show_path"] = not g["show_path"]

                elif g["state"] == "dead":
                    g["state"]     = "playing"
                    g["dead_timer"] = 0

                elif g["state"] == "playing":
                    c, r  = g["player"]
                    dc, dr = 0, 0
                    if   event.key in (pygame.K_UP,    pygame.K_z): dr = -1
                    elif event.key in (pygame.K_DOWN,  pygame.K_s): dr =  1
                    elif event.key in (pygame.K_LEFT,  pygame.K_q): dc = -1
                    elif event.key in (pygame.K_RIGHT, pygame.K_d): dc =  1

                    if (dc or dr) and passable(g["walls_h"], g["walls_v"], c, r, dc, dr):
                        g["player"] = [c+dc, r+dr]
                        g["steps"] += 1
                        g = check_powerup(g)
                        if g["player"] == [COLS-1, ROWS-1]:
                            g["state"] = "won"
                        else:
                            g = check_collision(g)

        if g["state"] == "playing":
            # Timer global
            g["elapsed_ms"] += dt

            # Invincibilité
            if g["invincible_ms"] > 0:
                g["invincible_ms"] = max(0, g["invincible_ms"] - dt)

            # Apparition de l'étoile après POWERUP_SPAWN_S secondes
            if g["powerup_pos"] is None and g["invincible_ms"] == 0:
                if g["elapsed_ms"] >= POWERUP_SPAWN_S * 1000:
                    g["powerup_pos"] = spawn_powerup(
                        g["walls_h"], g["walls_v"], g["player"])

            # Déplacement ennemis
            g["enemy_timer"] += dt
            if g["enemy_timer"] >= ENEMY_STEP_MS:
                g["enemy_timer"] = 0
                invincible = g["invincible_ms"] > 0
                for e in g["enemies"]:
                    e.step(g["walls_h"], g["walls_v"], g["player"], invincible)
                if not invincible:
                    g = check_collision(g)

        draw_game(g, tick)

    pygame.quit()


if __name__ == "__main__":
    main()