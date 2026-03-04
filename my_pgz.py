import pgzrun
import random


# Розміри вікна
SIZE = 24  # Базовий розмір спрайта
HEIGHT = SIZE * 16
WIDTH = SIZE * 16

# Глобальні змінні
bricks = []
golds = []
player = None
score = 0
base_speed = 0.2
camera_offset = (0, 0)
game_over = False
level_data = []  # Список для зберігання згенерованого рівня




def level_generator():
    """Генерація рівня"""
    global level_data
    level_list = []

    for y in range(1, 1000):
        if y % 3 != 0:
            s = '0' * 16
        else:
            correct = False
            while not correct and y >= 3:
                n_b = random.randint(3, 8)
                n_s = random.randint(0, 16 - n_b)
                s = n_s * '0' + n_b * 'b' + (16 - n_b - n_s) * '0'
                if level_list[y - 4].find('b') <= s.find('b') and level_list[y - 4].rfind('b') >= s.rfind('b'):
                    correct = False
                elif level_list[y - 4].rfind('b') < s.find('b') and s.find('b') - level_list[y - 4].rfind('b') > 2:
                    correct = False
                elif level_list[y - 4].find('b') > s.rfind('b') and level_list[y - 4].find('b') > s.rfind('b') > 2:
                    correct = False
                else:
                    correct = True

        level_list.append(s)
    
    # Додавання золота
    for i in range(len(level_list) - 1, 0, -1):
        left = level_list[i].find('b')
        right = level_list[i].rfind('b')
        if left != right:
            p = random.randint(left, right)
            level_list[i - 1] = p * '0' + 'g' + (16 - p - 1) * '0'

    # Фінальні рядки: гравець і підлога
    level_list.extend(['0000000p00000000', 'b' * 16])
    
    # Зберігаємо у глобальний список 
    level_data = level_list



def render_level():
    """Відображення рівня зі списку level_data"""
    global player, bricks, golds
    
    # Очищаємо попередні об'єкти (для безпеки при повторному виклику)
    bricks = []
    golds = []
    player = None
    
    # Реверсуємо рівень
    level = level_data[::-1]
    
    for y in range(len(level)):
        for x in range(len(level[0])):
            cell = level[y][x]
            if cell == 'b':
                bricks.append(Bricks(random.choice(['brick_un', 'brick_mut']), y, x))
            elif cell == 'g':
                golds.append(Golds('gold', y, x))
            elif cell == 'p':
                player = Player(y, x)


class Bricks(Actor):
    """Клас цеглин"""
    def __init__(self, elem, y, x):
        super().__init__(elem)
        self.scale = SIZE / self.width
        self.y = HEIGHT // 2 - y * SIZE + 12
        self.x = x * SIZE + SIZE // 2


class Golds(Actor):
    """Клас золота"""
    def __init__(self, elem, y, x):
        super().__init__(elem)
        self.scale = (SIZE // 4) / self.width * 3
        self.x = x * SIZE + SIZE // 2
        self.y = HEIGHT // 2 - y * SIZE + SIZE - self.height // 2


class Player(Actor):
    """Клас гравця"""
    def __init__(self, y, x):
        super().__init__('player')
        self.scale = 1
        self.x = x * SIZE + SIZE // 2
        self.y = 180
        
        # Анімації
        self.anim_right = [f'right{i}' for i in range(1, 5)]
        self.anim_left = [f'left{i}' for i in range(1, 5)]
        self.anim_rightup = [f'rightup{i}' for i in range(1, 5)]
        self.anim_leftup = [f'leftup{i}' for i in range(1, 5)]
        self.anim_down = 'down'
        self.anim_stop = 'player'
        
        self.dx = 0
        self.dy = 0
        self.speed_x = 1
        self.speed_y = 16
        self.onGround = False
        self.index_animation = 1

    def update(self):
        """Оновлення гравця"""
        # Керування по X
        if keyboard.right:
            self.dx += self.speed_x
            if self.dx > SIZE // 4:
                self.dx = SIZE // 4
        elif keyboard.left:
            self.dx -= self.speed_x
            if self.dx < -SIZE // 4:
                self.dx = -SIZE // 4
        else:
            self.dx = 0

        # Стрибок
        if keyboard.space and self.can_jump():
            self.dy -= self.speed_y
            sounds.jump.play()

        # Гравітація
        if not self.onGround:
            self.dy += 1

        # Анімація та фізика
        self.animate()
        self.x += self.dx
        self.collider_x()
        self.y += self.dy
        self.collider_y()
        self.collect_golds()

    def animate(self):
        """Логіка анімації"""
        if self.dy == 1:  # На землі
            if self.dx > 0:
                self.image = self.anim_right[self.index_animation]
            elif self.dx < 0:
                self.image = self.anim_left[self.index_animation]
            else:
                self.image = self.anim_stop
                self.index_animation = 0
        else:
            if self.dy < 1 and self.dx > 0:
                self.image = self.anim_rightup[self.index_animation]
            elif self.dy < 1 and self.dx < 0:
                self.image = self.anim_leftup[self.index_animation]
            elif self.dy > 1:
                self.image = self.anim_down
        
        self.index_animation += 1
        if self.index_animation > 3:
            self.index_animation = 0

    def can_jump(self):
        """Перевірка можливості стрибка"""
        self.y += 10
        for b in bricks:
            if self.colliderect(b):
                self.y -= 10
                return True
        self.y -= 10
        return False

    def collider_x(self):
        """Колізія по горизонталі"""
        for b in bricks:
            if self.colliderect(b):
                if self.dx > 0:
                    self.right = b.left
                elif self.dx < 0:
                    self.left = b.right
        
        # Межі екрану
        if self.right >= WIDTH:
            self.right = WIDTH
        if self.left <= 0:
            self.left = 0

    def collider_y(self):
        """Колізія по вертикалі"""
        self.onGround = False
        for b in bricks:
            if self.colliderect(b):
                if self.dy > 0:
                    self.bottom = b.top
                    self.onGround = True
                elif self.dy < 0:
                    self.top = b.bottom
                self.dy = 0

    def collect_golds(self):
        """Збір золота"""
        global score
        for g in golds[:]:
            if self.colliderect(g):
                golds.remove(g)
                score += 50
                sounds.rings.play()


def draw():
    """Малювання всіх об'єктів"""
    screen.clear()
    
    for brick in bricks:
        brick.draw()
    
    for gold in golds:
        gold.draw()
    
    if player:
        player.draw()
    
    screen.draw.text(f'ОЧКИ: {score}', (4, 4), color='white')
    
    if game_over:
        screen.draw.text(f'ВИ ПРОГРАЛИ. ОЧКИ: {score}', 
                        center=(WIDTH//2, HEIGHT//2), 
                        color='white')
        screen.draw.rect(Rect((WIDTH//2 - 120, HEIGHT//2 - 20), (250, 40)), 'gray')


def update():
    """Оновлення гри"""
    global score, base_speed, game_over
    
    if not game_over and player:
        player.update()
        
        # Рух камери (прокрутка рівня)
        for brick in bricks:
            brick.y += base_speed
        for gold in golds:
            gold.y += base_speed
        player.y += base_speed
        
        # Накопичення очок
        score += 1
        
        # Прискорення гри
        if score > 2400:
            base_speed = 1.5
        elif score > 1600:
            base_speed = 1
        elif score > 800:
            base_speed = 0.5
        
        # Умова програшу
        if player.top >= HEIGHT:
            game_over = True            
            sounds.gameover.play()


def on_key_down(key):
    """Обробка клавіш (керування в update)"""
    pass


# === ІНІЦІАЛІЗАЦІЯ ===
level_generator()   # Генеруємо рівень у список
render_level()      # Створюємо об'єкти зі списку

# Запуск гри
pgzrun.go()