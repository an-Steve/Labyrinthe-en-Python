#  Maze Runner — Labyrinthe en Python
<img width="902" height="802" alt="image" src="https://github.com/user-attachments/assets/b61b9e6d-8768-4db7-9c77-99a152f35c31" />


Un jeu de labyrinthe en **Python / Pygame** avec ennemis intelligents, power-up invincibilité et affichage du chemin optimal (BFS).

---

##  Fonctionnalités

- **Labyrinthe généré aléatoirement** à chaque partie (algorithme DFS)
- **Chemin le plus court** calculé et affiché en temps réel (algorithme BFS)
- **4 ennemis** avec comportement en deux modes :
  - 🟣 **Patrouille** — l'ennemi se balade dans sa zone fixe
  - 🔴 **Chasse** — il fonce vers vous dès que vous entrez dans son rayon
  - 🔵 **Fuite** — il vous évite quand vous êtes invincible
- **Système de vies** (3 cœurs)
- **Timer** avec barre de progression
- **Power-up étoile ⭐** — apparaît après 30 secondes, rend le joueur invincible 8 secondes

---

##  Installation

**Prérequis :** Python 3.8+

```bash
# Cloner le dépôt
git clone https://github.com/votre-utilisateur/maze-runner.git
cd maze-runner

# Installer la dépendance
pip install pygame

# Lancer le jeu
python maze_game.py
```

---

##  Contrôles

| Touche | Action |
|--------|--------|
| `Z` / `↑` | Monter |
| `S` / `↓` | Descendre |
| `Q` / `←` | Gauche |
| `D` / `→` | Droite |
| `H` | Afficher / cacher le chemin optimal |
| `N` | Nouveau labyrinthe |

---

##  Algorithmes

### Génération — DFS (Depth-First Search)
Le labyrinthe est creusé cellule par cellule via un parcours en profondeur récursif depuis le coin haut-gauche. Chaque cellule n'est visitée qu'une fois, ce qui garantit un labyrinthe sans boucle (arbre couvrant).

### Chemin optimal — BFS (Breadth-First Search)
Le chemin le plus court entre l'entrée `(0,0)` et la sortie `(19,14)` est calculé à l'initialisation de chaque partie. Appuyez sur `H` pour le visualiser en orange.

### IA ennemis — BFS adaptatif
Chaque ennemi utilise BFS pour :
- **Chasser** le joueur quand il est à ≤ 6 cases
- **Fuir** dans la direction opposée pendant l'invincibilité
- **Patrouiller** dans une zone de rayon 3 autour de son point d'ancrage

---

##  Power-up Invincibilité

```
Jouez pendant 30 secondes
        ↓
Une étoile ⭐ apparaît près de vous
        ↓
Marchez dessus → 8 secondes d'invincibilité
        ↓
Les ennemis deviennent bleus et fuient !
```

---

##  Structure du projet

```
maze-runner/
│
├── maze_game.py      # fichier principal — tout le jeu
└── README.md
```

---

##  Paramètres configurables

En tête de `maze_game.py`, vous pouvez ajuster :

| Paramètre | Valeur par défaut | Description |
|-----------|:-----------------:|-------------|
| `COLS` / `ROWS` | `20` / `15` | Taille de la grille |
| `NUM_ENEMIES` | `4` | Nombre d'ennemis |
| `LIVES` | `3` | Nombre de vies |
| `ACTIVATION_DIST` | `6` | Rayon d'activation des ennemis (cases) |
| `PATROL_DIST` | `3` | Rayon de patrouille |
| `ENEMY_STEP_MS` | `700` | Vitesse ennemis (ms par pas) |
| `POWERUP_SPAWN_S` | `30` | Délai avant apparition de l'étoile (s) |
| `INVINCIBLE_MS` | `8000` | Durée de l'invincibilité (ms) |

---

##  Dépendances

| Bibliothèque | Version | Usage |
|--------------|---------|-------|
| `pygame` | ≥ 2.0 | Affichage, événements, rendu |
| `collections.deque` | stdlib | File BFS |
| `random` | stdlib | Génération DFS, patrouille |

---

##  Licence
Par ANTON NELCON Steve

MIT — libre d'utilisation et de modification.
