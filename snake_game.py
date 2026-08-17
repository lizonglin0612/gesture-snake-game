"""
手势识别贪吃蛇 —— Python + OpenCV + MediaPipe
控制方式: 食指指尖(labmnd 8) 引导蛇头移动
操作:   r = 重新开始
        q = 退出
        把手移开屏幕中央可暂停/避免误判
"""

import math
import random
import time
from collections import deque
from typing import Optional, Tuple

import cv2
import mediapipe as mp
import numpy as np


# ----------------------------- 颜色常量 (BGR) ----------------------------- #
COLOR_BG          = (40, 44, 52)         # 背景
COLOR_GRID        = (60, 64, 72)         # 网格线
COLOR_SNAKE_HEAD  = (76, 175,  80)       # 蛇头 (亮绿)
COLOR_SNAKE_BODY  = (96, 145,  65)       # 蛇身 (暗绿)
COLOR_FOOD        = (  0, 110, 220)      # 食物 (橙红)
COLOR_TEXT        = (245, 245, 245)      # 文本 (白)
COLOR_TEXT_SHADOW = (  0,   0,   0)      # 文本阴影 (黑)
COLOR_PANEL       = ( 30,  34,  40)      # 信息面板
COLOR_OVERLAY     = (  0,   0,   0)      # 半透明遮罩


# ----------------------------- 游戏参数 ----------------------------- #
GAME_WIDTH       = 960          # 游戏窗口宽度
GAME_HEIGHT      = 720          # 游戏窗口高度
CELL_SIZE        = 24           # 每格像素
GRID_W           = GAME_WIDTH  // CELL_SIZE
GRID_H           = GAME_HEIGHT // CELL_SIZE

INITIAL_LENGTH   = 4            # 初始蛇身长度
SNAWN_INTERVAL   = 0.15         # 蛇身前进一格所需秒数 (越小越快)
LERP_ALPHA       = 0.35         # 蛇头追随指尖的平滑系数 (0~1)
HAND_AREA_RATIO  = 0.03         # 触发控制: 指尖需移出中心区域的比例 (越小越灵敏)


# ============================== 工具函数 ============================== #
def overlay_text(img, text, org, font_scale=0.7, color=COLOR_TEXT,
                 thickness=2, shadow=True):
    """在画面上绘制带阴影的文本,避免在亮色背景上看不清"""
    if shadow:
        cv2.putText(img, text, (org[0] + 2, org[1] + 2),
                    cv2.FONT_HERSHEY_SIMPLEX, font_scale,
                    COLOR_TEXT_SHADOW, thickness + 1, cv2.LINE_AA)
    cv2.putText(img, text, org, cv2.FONT_HERSHEY_SIMPLEX,
                font_scale, color, thickness, cv2.LINE_AA)


def grid_to_pixel(cell: Tuple[int, int]) -> Tuple[int, int]:
    """格子坐标 -> 像素中心"""
    cx, cy = cell
    return int(cx * CELL_SIZE + CELL_SIZE / 2), int(cy * CELL_SIZE + CELL_SIZE / 2)


def pixel_to_grid(pt: Tuple[int, int]) -> Tuple[int, int]:
    """像素坐标 -> 格子坐标 (自动裁剪边界)"""
    x, y = pt
    x = max(0, min(GAME_WIDTH - 1, x))
    y = max(0, min(GAME_HEIGHT - 1, y))
    return x // CELL_SIZE, y // CELL_SIZE


def is_palm_open(hand_landmarks) -> bool:
    """检测五指是否张开(掌心朝向摄像头时)。
    返回 True 当且仅当至少 4 根手指明显伸直。"""
    lm = hand_landmarks.landmark
    extended = 0
    # 四指(食/中/无名/小): tip 在 PIP 之上(y 更小)就算伸直
    for tip_id, pip_id in [(8, 6), (12, 10), (16, 14), (20, 18)]:
        if lm[tip_id].y < lm[pip_id].y - 0.02:
            extended += 1
    # 拇指: 用 tip(4) 离 IP(3) 的横向距离判断
    if abs(lm[4].x - lm[2].x) > 0.04:
        extended += 1
    return extended >= 4


# ============================== 贪吃蛇 ============================== #
class SnakeGame:
    """贪吃蛇核心逻辑。坐标系: 格子坐标 (col, row), 原点在左上角"""

    def __init__(self):
        self.reset()

    def reset(self):
        # 初始位置在画面中央, 向右移动
        mid = (GRID_W // 2, GRID_H // 2)
        self.snake: deque = deque()
        for i in range(INITIAL_LENGTH):
            self.snake.appendleft((mid[0] - i, mid[1]))
        self.direction = (1, 0)        # (dx, dy)
        self.pending_direction = self.direction
        self.food = self._spawn_food()
        self.score = 0
        self.alive = True
        self.last_step = time.time()
        self.food_eaten_flash = 0.0    # 吃到食物时的高亮剩余时间

    def _spawn_food(self) -> Tuple[int, int]:
        """在空地上随机生成食物, 避免和蛇身重叠"""
        empty = [
            (x, y)
            for x in range(GRID_W)
            for y in range(GRID_H)
            if (x, y) not in self.snake
        ]
        if not empty:
            # 通关: 整屏填满,直接胜利
            return None
        return random.choice(empty)

    def set_direction(self, target_cell: Tuple[int, int]):
        """根据食指指尖所在格子更新蛇头方向。
        行为:
          - 主方向对齐(横/竖)→ 直接转
          - 反向(180°):蛇身 < 3 节可直接掉头;否则按"次要轴"先转 90°,
            用户下一帧再指反方向即可完成两步掉头,既不撞自己又灵活
        """
        head = self.snake[0]
        dx = target_cell[0] - head[0]
        dy = target_cell[1] - head[1]

        if dx == 0 and dy == 0:
            return

        # 主方向: |dx| vs |dy| 谁大
        if abs(dx) >= abs(dy):
            primary = (1 if dx > 0 else -1, 0)
            secondary = (0, 1 if dy > 0 else -1)
        else:
            primary = (0, 1 if dy > 0 else -1)
            secondary = (1 if dx > 0 else -1, 0)

        opp = (-self.direction[0], -self.direction[1])
        # 情况 1: 主方向不是反方向 → 直接用主方向
        if primary != opp:
            self.pending_direction = primary
            return

        # 情况 2: 主方向是反方向,蛇身很短(< 3) → 允许直接掉头
        if len(self.snake) < 3:
            self.pending_direction = primary
            return

        # 情况 3: 主方向是反方向,蛇身够长 → 先转 90°(两步掉头)
        if secondary != opp:
            self.pending_direction = secondary
            return

        # 次要轴也不行(手指刚好对角),保持原方向
        # 不更新 pending_direction,蛇继续按当前 direction 走

    def step(self):
        """推进一格。返回是否吃到食物"""
        if not self.alive:
            return False

        # 防御: 游戏还活着但食物消失(理论上不该发生,加个保险)
        if self.food is None:
            self.food = self._spawn_food()
            if self.food is None:           # 地图满,胜利
                self.alive = False
                return False

        now = time.time()
        if now - self.last_step < SNAWN_INTERVAL:
            return False
        self.last_step = now

        self.direction = self.pending_direction
        head_x, head_y = self.snake[0]
        new_head = (head_x + self.direction[0], head_y + self.direction[1])

        # 撞墙
        if not (0 <= new_head[0] < GRID_W and 0 <= new_head[1] < GRID_H):
            self.alive = False
            return False

        # 撞自己 (尾部在本帧会移动,所以尾部不算碰撞,除非吃到食物)
        ate = self.food is not None and new_head == self.food
        body = set(self.snake)
        if not ate:
            body.discard(self.snake[-1])   # 尾部将移开
        if new_head in body:
            self.alive = False
            return False

        self.snake.appendleft(new_head)
        if ate:
            self.score += 1
            self.food_eaten_flash = 0.25
            self.food = self._spawn_food()
        else:
            self.snake.pop()
        return ate

    def draw(self, img: np.ndarray):
        """将游戏画面叠加到 img 上 (img 是 BGR numpy 数组)"""
        # 1. 半透明游戏底板
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (GAME_WIDTH, GAME_HEIGHT),
                      COLOR_BG, -1)
        cv2.addWeighted(overlay, 0.75, img, 0.25, 0, img)

        # 2. 网格
        for x in range(0, GAME_WIDTH, CELL_SIZE):
            cv2.line(img, (x, 0), (x, GAME_HEIGHT), COLOR_GRID, 1)
        for y in range(0, GAME_HEIGHT, CELL_SIZE):
            cv2.line(img, (0, y), (GAME_WIDTH, y), COLOR_GRID, 1)

        # 3. 食物 (带脉动 + 光晕,显眼一些)
        if self.food is not None:
            pulse = 1.0 + 0.12 * math.sin(time.time() * 6)
            cx, cy = grid_to_pixel(self.food)
            # 外圈呼吸光晕
            halo_r = int(CELL_SIZE * 0.65 * pulse)
            halo_overlay = img.copy()
            cv2.circle(halo_overlay, (cx, cy), halo_r, COLOR_FOOD, -1)
            cv2.addWeighted(halo_overlay, 0.35, img, 0.65, 0, img)
            # 主圆
            r = int(CELL_SIZE * 0.45 * pulse)
            cv2.circle(img, (cx, cy), r, COLOR_FOOD, -1, cv2.LINE_AA)
            cv2.circle(img, (cx, cy), r, (255, 255, 255), 2, cv2.LINE_AA)
            # 中心白点
            cv2.circle(img, (cx, cy), 3, (255, 255, 255), -1, cv2.LINE_AA)

        # 4. 蛇身
        for i, (gx, gy) in enumerate(self.snake):
            cx, cy = grid_to_pixel((gx, gy))
            half = CELL_SIZE // 2 - 2
            if i == 0:
                color = COLOR_SNAKE_HEAD
                # 蛇头额外画个"眼睛"指向运动方向
                cv2.rectangle(img, (cx - half, cy - half),
                              (cx + half, cy + half), color, -1, cv2.LINE_AA)
                ex = cx + self.direction[0] * 6
                ey = cy + self.direction[1] * 6
                cv2.circle(img, (ex - 4, ey - 4), 2, (255, 255, 255), -1)
                cv2.circle(img, (ex + 4, ey - 4), 2, (255, 255, 255), -1)
            else:
                # 渐变: 越靠后越暗
                t = min(1.0, i / max(1, len(self.snake) - 1))
                color = tuple(int(COLOR_SNAKE_BODY[j] * (1 - 0.5 * t))
                              for j in range(3))
                cv2.rectangle(img, (cx - half, cy - half),
                              (cx + half, cy + half), color, -1, cv2.LINE_AA)

        # 5. 吃到食物高亮
        if self.food_eaten_flash > 0:
            self.food_eaten_flash -= 1 / 30
            flash = img.copy()
            cv2.rectangle(flash, (0, 0), (GAME_WIDTH, GAME_HEIGHT),
                          (255, 255, 255), -1)
            cv2.addWeighted(flash, max(0, self.food_eaten_flash) * 0.6,
                            img, 1 - max(0, self.food_eaten_flash) * 0.6,
                            0, img)

        # 6. HUD
        self._draw_hud(img)

        # 7. 死亡遮罩
        if not self.alive:
            self._draw_gameover(img)

    def _draw_hud(self, img: np.ndarray):
        # 顶部信息条
        cv2.rectangle(img, (0, 0), (GAME_WIDTH, 40), COLOR_PANEL, -1)
        overlay_text(img, f"Score: {self.score}", (16, 28),
                     font_scale=0.7, thickness=2)
        overlay_text(img, f"Length: {len(self.snake)}",
                     (200, 28), font_scale=0.7, thickness=2)
        overlay_text(img, "食指引导蛇头  |  r=重开  q=退出",
                     (GAME_WIDTH - 360, 28), font_scale=0.55, thickness=2)

    def _draw_gameover(self, img: np.ndarray):
        overlay = img.copy()
        cv2.rectangle(overlay, (0, 0), (GAME_WIDTH, GAME_HEIGHT),
                      COLOR_OVERLAY, -1)
        cv2.addWeighted(overlay, 0.55, img, 0.45, 0, img)

        overlay_text(img, "GAME OVER",
                     (GAME_WIDTH // 2 - 200, GAME_HEIGHT // 2 - 40),
                     font_scale=1.6, thickness=4)
        overlay_text(img, f"Final Score: {self.score}",
                     (GAME_WIDTH // 2 - 130, GAME_HEIGHT // 2 + 20),
                     font_scale=0.9, thickness=2)
        overlay_text(img, "Press 'r' to restart  |  'q' to quit",
                     (GAME_WIDTH // 2 - 220, GAME_HEIGHT // 2 + 60),
                     font_scale=0.6, thickness=2)
        overlay_text(img, "OR open your palm for 0.5s to restart",
                     (GAME_WIDTH // 2 - 230, GAME_HEIGHT // 2 + 95),
                     font_scale=0.55, thickness=2)


# ============================== 主循环 ============================== #
def main():
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("[ERROR] 无法打开摄像头")
        return
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    mp_hands = mp.solutions.hands
    hands = mp_hands.Hands(
        static_image_mode=False,
        max_num_hands=1,
        model_complexity=0,            # 0 = 速度优先, 1 = 精度优先
        min_detection_confidence=0.4,  # 调低,更宽松(原 0.6 太严)
        min_tracking_confidence=0.3,   # 调低,跟踪更宽容
    )

    game = SnakeGame()
    last_finger_pt: Optional[Tuple[int, int]] = None
    no_hand_frames = 0
    palm_open_start: Optional[float] = None   # 五指张开计时起点(用于游戏结束后手势重开)

    win = "Hand-Controlled Snake  (q quit | r restart)"
    cv2.namedWindow(win, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(win, GAME_WIDTH, GAME_HEIGHT)

    print("[INFO] 已启动。把食指对准摄像头, 用指尖引导蛇头。")
    print("       按 r 重新开始, 按 q 退出。")

    while True:
        ok, frame = cap.read()
        if not ok:
            print("[WARN] 摄像头画面读取失败")
            break

        # 1. 镜像翻转 (左右手更自然)
        frame = cv2.flip(frame, 1)
        h, w = frame.shape[:2]
        # 缩放为游戏窗口大小
        if (w, h) != (GAME_WIDTH, GAME_HEIGHT):
            frame = cv2.resize(frame, (GAME_WIDTH, GAME_HEIGHT))

        # 2. MediaPipe 推理
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        rgb.flags.writeable = False
        result = hands.process(rgb)
        rgb.flags.writeable = True

        finger_target: Optional[Tuple[int, int]] = None
        if result.multi_hand_landmarks:
            no_hand_frames = 0
            hand_landmarks = result.multi_hand_landmarks[0]
            # 食指尖: landmark 8
            tip = hand_landmarks.landmark[8]
            x = int(tip.x * GAME_WIDTH)
            y = int(tip.y * GAME_HEIGHT)
            finger_target = (x, y)

            # 在画面上画出食指骨架 + 大黄圈(便于一眼看到识别状态)
            mp.solutions.drawing_utils.draw_landmarks(
                frame, hand_landmarks, mp_hands.HAND_CONNECTIONS,
                mp.solutions.drawing_utils.DrawingSpec(
                    color=(0, 255, 128), thickness=3, circle_radius=4),
                mp.solutions.drawing_utils.DrawingSpec(
                    color=(200, 200, 200), thickness=2),
            )
            # 双层大黄圈,高对比度,容易看见
            cv2.circle(frame, (x, y), 18, (0, 0, 0),     3, cv2.LINE_AA)
            cv2.circle(frame, (x, y), 18, (0, 255, 255), 2, cv2.LINE_AA)
            cv2.circle(frame, (x, y),  6, (0, 255, 255), -1, cv2.LINE_AA)
        else:
            no_hand_frames += 1

        # 3. 控制蛇: 平滑移动 + 仅在指尖离开中心区时跟随
        #    死亡状态下: 五指张开持续 0.5s 自动重开(免去按键盘)
        if finger_target is not None and result.multi_hand_landmarks:
            hand_lm = result.multi_hand_landmarks[0]
            if game.alive:
                cx0, cy0 = GAME_WIDTH // 2, GAME_HEIGHT // 2
                tx, ty = finger_target
                # 中心死区: 指尖停留在中心时蛇保持原方向
                if (abs(tx - cx0) > GAME_WIDTH * HAND_AREA_RATIO
                        or abs(ty - cy0) > GAME_HEIGHT * HAND_AREA_RATIO):
                    if last_finger_pt is None:
                        last_finger_pt = finger_target
                    else:
                        lx = int(LERP_ALPHA * tx + (1 - LERP_ALPHA) * last_finger_pt[0])
                        ly = int(LERP_ALPHA * ty + (1 - LERP_ALPHA) * last_finger_pt[1])
                        last_finger_pt = (lx, ly)
                    cell = pixel_to_grid(last_finger_pt)
                    game.set_direction(cell)
                palm_open_start = None
            else:
                # 死亡状态: 检测五指张开重开
                if is_palm_open(hand_lm):
                    if palm_open_start is None:
                        palm_open_start = time.time()
                    elif time.time() - palm_open_start > 0.5:
                        game.reset()
                        last_finger_pt = None
                        no_hand_frames = 0
                        palm_open_start = None
                else:
                    palm_open_start = None
        else:
            last_finger_pt = None
            palm_open_start = None

        # 4. 推进游戏
        game.step()

        # 5. 在画面上叠加游戏元素
        game.draw(frame)

        # 6. 状态栏: 实时显示识别状态 + 操作提示
        if result.multi_hand_landmarks:
            status = "HAND: ON  (move finger to steer)"
            status_color = (76, 220, 100)
        else:
            status = "HAND: OFF (show palm to camera)"
            status_color = (60, 120, 230)
        # 右上角状态条
        cv2.rectangle(frame, (GAME_WIDTH - 280, 48),
                      (GAME_WIDTH - 6, 80), COLOR_PANEL, -1)
        overlay_text(frame, status, (GAME_WIDTH - 270, 71),
                     font_scale=0.45, thickness=1, color=status_color,
                     shadow=False)
        # 底部操作提示
        if no_hand_frames > 10:
            overlay_text(frame,
                         "Tip: palm faces camera, fingers spread, ~30cm away",
                         (GAME_WIDTH // 2 - 260, GAME_HEIGHT - 20),
                         font_scale=0.5, thickness=2,
                         color=(100, 180, 255))

        # 死亡状态下显示"五指张开重开"倒计时进度条
        if not game.alive and palm_open_start is not None:
            remain = max(0.0, 0.5 - (time.time() - palm_open_start))
            pct = 1.0 - remain / 0.5
            bar_w = 280
            x0 = GAME_WIDTH // 2 - bar_w // 2
            y0 = GAME_HEIGHT // 2 + 115
            cv2.rectangle(frame, (x0, y0), (x0 + bar_w, y0 + 14),
                          (80, 80, 80), -1)
            cv2.rectangle(frame, (x0, y0), (x0 + int(bar_w * pct), y0 + 14),
                          (76, 175, 80), -1)

        cv2.imshow(win, frame)
        # waitKey 设到 30ms 让按键更容易被捕获(原来 1ms 太短会漏键)
        key = cv2.waitKey(30) & 0xFF
        if key == ord('q'):
            break
        if key == ord('r'):
            game.reset()
            last_finger_pt = None
            no_hand_frames = 0
            palm_open_start = None

    cap.release()
    cv2.destroyAllWindows()
    hands.close()


if __name__ == "__main__":
    main()
