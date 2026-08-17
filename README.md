# 手势识别贪吃蛇 🐍✋

> 用 **Python + OpenCV + MediaPipe** 实现的摄像头手势贪吃蛇 —— 食指指哪蛇去哪,完全无键盘操作。

![demo](https://img.shields.io/badge/python-3.8%2B-blue) ![mediapipe](https://img.shields.io/badge/mediapipe-0.10.14-green) ![opencv](https://img.shields.io/badge/opencv-4.8%2B-orange)

---

## ✨ 功能特性

| 特性 | 说明 |
|---|---|
| 🖐 **手势控制** | 食指指尖引导蛇头方向,实时跟随 |
| 🤚 **手势重开** | 死后张开五指 0.5 秒自动重开 |
| ⌨️ **键盘兜底** | `r` 重新开始 / `q` 退出 |
| 🎯 **两步掉头** | 反方向不会"卡死",智能分两步掉头,既灵活又不撞自己 |
| 🔄 **平滑控制** | 指尖位置插值,蛇头跟手不抖 |
| 💀 **死区设计** | 指尖在中心区时蛇保持原方向,避免误操作 |
| 🎨 **手绘风格** | 蛇头有"眼睛"、食物有脉动光晕、吃食物有高亮闪烁 |
| 📊 **状态栏** | 实时显示识别状态、操作提示、分数、长度 |

---

## 🚀 快速开始(Windows 用户)

### 方式一:一键启动(最省事)

直接双击 **`run.bat`** 即可。脚本会自动:
1. 检测 Python 是否安装
2. 检测依赖是否齐全
3. 没装就用**清华源**自动装(国内秒下)
4. 启动游戏

> 嫌 `.bat` 丑的话,改用 **`run.ps1`**(PowerShell 版,体验更好)

### 方式二:手动启动

如果双击启动有问题,或者你想看每一步输出:

```powershell
# 1. 安装依赖(用清华源,国内几十 MB 秒下)
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 2. 启动游戏
python snake_game.py
```

### 方式三:虚拟环境(进阶用户,推荐)

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
python snake_game.py
```

---

## 🎮 玩法

### 基本操作

| 动作 | 方式 |
|---|---|
| 引导蛇头 | 把**食指指尖**指向你想去的方向 |
| 重新开始 | ① 死后张开五指撑 0.5 秒  ② 鼠标点游戏窗口后按 `r` |
| 退出 | 鼠标点游戏窗口后按 `q` |

### 手势识别关键姿势

| 姿势 | 识别效果 |
|---|---|
| 掌心朝向镜头 + 五指张开 | ✅ 最佳,识别率最高 |
| 掌心朝向镜头 + 食指伸出 | ✅ 可用,精准控制方向 |
| 侧面对着镜头 / 握拳 | ❌ 识别不到 |
| 手太近(< 20cm) | ❌ 占满画面,识别失败 |
| 手太远(> 80cm) | ❌ 关键点太密,识别失败 |

**最佳距离**:手离摄像头 **30~50cm**,手在画面里占 **1/4 ~ 1/3 高度**。

### 视觉反馈说明

- 🟡 **大黄圈** = 当前识别的食指尖位置
- 🟢 **绿色 L/直线** = 蛇(头亮、尾暗)
- 🟠 **橙色脉动圆** = 食物(有光晕,显眼)
- ⬛ **右上角** = `HAND: ON` ✅ 检测中 / `HAND: OFF` ❌ 丢失
- 🟩 **底部** = 提示文字(只在检测丢失时显示)

### 掉头机制(必看!)

贪吃蛇有个经典规则:**蛇头不能直接 180° 反向,会撞到自己第二节**。本项目用"两步掉头"解决:

```
场景:蛇向右走,你想掉头向左

第 1 帧: 手指指向左(略偏上/下)
         → 蛇先转 90°(向上或向下)

第 2 帧: 手指继续指左(此时已不是反方向)
         → 蛇再转 90°(向左)→ 完成掉头 ✅
```

蛇身 < 3 节时,允许直接反向(因为没第二节可以撞)。

---

## ⚙️ 配置参数

打开 `snake_game.py`,顶部常量区可以调:

```python
GAME_WIDTH       = 960       # 画面宽度(像素)
GAME_HEIGHT      = 720       # 画面高度
CELL_SIZE        = 24        # 网格每格像素
GRID_W           = GAME_WIDTH  // CELL_SIZE
GRID_H           = GAME_HEIGHT // CELL_SIZE

INITIAL_LENGTH   = 4         # 初始蛇身长度
SNAWN_INTERVAL   = 0.15      # 蛇前进一格的秒数 (越小越快)
LERP_ALPHA       = 0.35      # 蛇头跟随平滑系数 0~1 (越大越跟手,越小越平滑)
HAND_AREA_RATIO  = 0.03      # 中心死区 (0~0.5,越小越灵敏)
```

### 难度参考

| `SNAWN_INTERVAL` | 感受 |
|---|---|
| 0.25 | 慢节奏,适合新手 |
| **0.15** ← 默认 | 正常,跟手不累 |
| 0.10 | 紧张,高手向 |
| 0.05 | 地狱,光速 |

---

## 🐛 常见问题

### Q1: 双击 `run.bat` 一闪而过 / 没反应
**A**: 用管理员模式打开 PowerShell 或 cmd,然后手动运行:
```powershell
cd C:\你的项目路径\hand_snake
run.bat
```
看具体报错。

### Q2: 摄像头打不开
**A**: 检查:
- 摄像头有没有被其他程序占用(微信、QQ、Zoom 等要先关)
- Windows 设置 → 隐私 → 摄像头 → 允许桌面应用访问
- 试着把 `cv2.VideoCapture(0)` 改成 `1` 或 `2`(多摄像头时)

### Q3: pip 安装超慢
**A**: 启动脚本默认用清华源,理论上不会慢。如果还慢:
```powershell
# 一劳永逸设全局镜像
pip config set global.index-url https://pypi.tuna.tsinghua.edu.cn/simple
pip config set global.trusted-host pypi.tuna.tsinghua.edu.cn
```

### Q4: `AttributeError: module 'mediapipe' has no attribute 'solutions'`
**A**: 你装了 mediapipe 1.0+,本项目要求 0.10.x:
```powershell
pip install "mediapipe==0.10.14" -i https://pypi.tuna.tsinghua.edu.cn/simple --upgrade
```

### Q5: 按 r/q 没反应
**A**: OpenCV 窗口没拿到键盘焦点。**先用鼠标点一下游戏窗口**让它获得焦点,再按键即可。
或者直接用**张开五指 0.5 秒**手势重开(更丝滑)。

### Q6: 蛇老往一个方向跑 / 不跟手走
**A**:
- 看右上角是否 `HAND: ON`——不是就是识别问题
- 食指离开画面**中心区**才有反应(中心死区)
- 指尖位置实时显示大黄圈,黄圈在哪蛇就往哪走(看是否一致)

### Q7: 提示 "DLL load failed" 或 ImportError
**A**: 缺少 Visual C++ 运行库。下载安装 [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe)。

### Q8: 游戏卡顿 / 帧率低
**A**:
- 关掉其他占用摄像头的程序
- 降低 `GAME_WIDTH/HEIGHT`(比如 640×480)
- `model_complexity=0` 已经是速度优先,MediaPipe 这边没法再快
- 用 USB 2.0 摄像头换 USB 3.0 口试试

---

## 📁 文件结构

```
hand_snake/
├── snake_game.py      # 主程序(全部游戏逻辑)
├── requirements.txt   # Python 依赖列表
├── README.md          # 本文档
├── run.bat            # Windows 一键启动(cmd 版)
└── run.ps1            # Windows 一键启动(PowerShell 版)
```

---

## 🔧 技术栈

- **Python 3.8+**
- **OpenCV 4.8+** —— 摄像头采集、画面绘制
- **MediaPipe 0.10.14** —— 手部 21 个关键点检测
- **NumPy** —— 矩阵运算

## 🧠 核心实现

| 模块 | 关键点 |
|---|---|
| 手部检测 | `mp.solutions.hands`,取 `landmark[8]`(食指尖) |
| 平滑控制 | 指尖位置线性插值 `LERP_ALPHA=0.35` |
| 中心死区 | 指尖停留中心时蛇不动,避免误触 |
| 方向控制 | 主方向对齐 + 反向时"两步掉头" |
| 掉头安全 | 蛇身 < 3 节允许直接反向,否则两步掉头 |
| 手势重开 | 死亡时检测五指张开 0.5 秒,自动重置 |
| 视觉反馈 | 状态栏 + 进度条 + 食指大黄圈 + 食物光晕 |

## 📜 许可

本项目仅供学习交流,随便用、随便改、随便传。

---

## 💡 后续可以加的功能(抛砖引玉)

- [ ] 握拳 = 暂停,张开 = 继续
- [ ] 双手识别,支持双人对战
- [ ] 难度递增(随分数自动加速)
- [ ] 障碍物 / 传送门
- [ ] 录制回放 / 排行榜
- [ ] 打包成 exe(用 PyInstaller)给没装 Python 的朋友玩

有想加的功能随时说 🚀
