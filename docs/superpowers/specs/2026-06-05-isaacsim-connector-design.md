# Multiverse-IsaacSim-Connector — Isaac Sim 场景状态发布模块 设计文档

日期：2026-06-05
状态：已确认，待实现

> 命名约定：**项目 / repo 名 = `Multiverse-IsaacSim-Connector`**；其中的 **Python 包名 =
> `isaacsim_connector`**（repo 名含连字符不能作包名，故区分）。

## 目标

提供一个**独立 repo `Multiverse-IsaacSim-Connector`**，内含可 `import` 的 Python 包
`isaacsim_connector`，把 Isaac Sim 场景中
指定根路径下所有可变换 Xform prim 的**世界位姿（position + quaternion）**发布到 Multiverse
Server，作用类似 ROS 的 TF broadcaster —— 单向发布、反映仿真运行时的真实场景状态。

模块基于 `Multiverse-ClientPy` 的 `MultiverseClient` 基类构建，但 **不放在 Multiverse-ClientPy
项目内**，而是作为单独 repo，把 Multiverse-ClientPy 当依赖引入。

## 需求共识

- **独立 repo** `Multiverse-IsaacSim-Connector`，包名 `isaacsim_connector`，可 `import` 进用户的 Isaac Sim 脚本。
- 发布范围：**指定根路径下所有可变换的 Xform prim**（递归）。
- 发布内容：每个 prim 的**世界位姿** = position(xyz) + quaternion。
- 方向：**只发布**（Isaac Sim → Multiverse Server，单向）。
- 驱动方式：**手动驱动** —— 暴露 `update()`，用户在自己的仿真循环里每步调用。
- prim 集合：**支持动态重扫**（prim 增减时重新握手）。
- 位姿来源：**思路 A** —— 用 Isaac Sim 的 `XFormPrim.get_world_poses()` 读实时世界位姿
  （Fabric/PhysX-aware），而非纯 USD `ComputeLocalToWorldTransform`（后者在 PhysX 运行时可能读到陈旧值）。
- 依赖形态：**git submodule + sys.path 引导**（见下）。

## 依赖 Multiverse-ClientPy 的方式

Multiverse-ClientPy（`github.com/Multiverse-Framework/Multiverse-ClientPy`）**没有打包元数据**，
且带平台相关的编译产物（`multiverse_client_pybind.*.so` / `.pyd` 及 `.dll`），无法直接
`pip install`。因此采用：

- 把 Multiverse-ClientPy 作为 **git submodule** 放在新 repo 的 `external/Multiverse-ClientPy/`，
  版本固定在某个 commit。
- 新包在导入时通过一个 **`_bootstrap.py`** 把该 submodule 目录前置加入 `sys.path`，使
  `multiverse_client_py`（Python 包）与 `multiverse_client_pybind`（顶层 `.so`/`.pyd`）都可导入。
- 不修改上游 Multiverse-ClientPy。

## Repo 结构

```
Multiverse-IsaacSim-Connector/           # repo 根
├── isaacsim_connector/                  # Python 包
│   ├── __init__.py                      # 触发 _bootstrap，导出 ScenePublisher
│   ├── _bootstrap.py                    # 把 external/Multiverse-ClientPy 加入 sys.path
│   ├── connector.py                     # MultiverseConnector
│   ├── discovery.py                     # discover_xforms(stage, root_paths)
│   ├── pose_reader.py                   # PoseReader（Isaac）
│   ├── isaac_compat.py                  # 吸收 Isaac import 路径差异
│   └── publisher.py                     # ScenePublisher（门面）
├── external/
│   └── Multiverse-ClientPy/             # git submodule
├── tests/
│   ├── test_discovery.py                # 纯 USD 单元测试
│   └── test_flatten.py                  # send_data 拍平 / object 名映射单元测试
├── docs/superpowers/specs/2026-06-05-isaacsim-connector-design.md
├── pyproject.toml                       # 本 repo 自己的打包元数据
├── .gitmodules
└── README.md
```

## 各单元职责

| 文件 | 单元 | 职责 | 依赖 |
|------|------|------|------|
| `_bootstrap.py` | — | 把 `external/Multiverse-ClientPy` 前置加入 `sys.path`；若找不到给可读错误 | 仅 stdlib |
| `connector.py` | `MultiverseConnector` | `MultiverseClient` 薄子类，实现 `loginfo/logwarn/_run` 与收发封装 | multiverse_client_py |
| `discovery.py` | `discover_xforms(stage, root_paths)` | 返回**有序**的可变换 Xform prim 路径列表 | 纯 `pxr.Usd`，可单元测试 |
| `pose_reader.py` | `PoseReader` | 用 Isaac `XFormPrim` 包住路径列表，`get_world_poses()` 批量返回 (pos, quat) | Isaac（思路 A） |
| `isaac_compat.py` | — | 吸收 `isaacsim.core.prims` vs 旧 `omni.isaac.core.prims` 差异，仅此一处 | Isaac |
| `publisher.py` | `ScenePublisher` | **用户 import 的门面**，串起上述单元，拥有 send_data 排列顺序与握手逻辑 | 组合 |

## 用户入口签名

```python
from isaacsim_connector import ScenePublisher

pub = ScenePublisher(stage, root_paths=["/World/objects"], port="5000")
pub.start()                 # 发现 prim + 握手
while simulating:
    world.step()
    pub.update()            # 每步发布所有 prim 的世界位姿
pub.stop()
```

`ScenePublisher` 构造参数：
- `stage`：USD stage（`pxr.Usd.Stage`）。
- `root_paths`：`List[str]`，递归发现的根路径。
- `port`：Multiverse client 端口（字符串）。
- 可选：`world_name` / `simulation_name`（默认给合理值）、`server_host` / `server_port`。

## 数据流

- **`start()`**
  1. `discover_xforms(stage, root_paths)` → 有序路径列表。
  2. 每个 prim：`request_meta_data["send"][<object_name>] = ["position", "quaternion"]`。
  3. `connect` → 握手 `_communicate(True)`。
  4. 建立 `PoseReader`（包住有序路径）。
- **`update()`**
  1. `PoseReader.get_world_poses()` → `(N,3)` position + `(N,4)` quaternion。
  2. 按发现顺序拍平成 `[sim_time, p0x,p0y,p0z, q0…, p1…, q1…, …]`。
  3. 赋给 `send_data` → `_communicate(False)`。
- **`rescan()`**
  1. 重新 `discover_xforms`。
  2. 路径集合变化 → 重建 meta_data 并重新握手 + 重建 `PoseReader`；未变 → 跳过。
- **`stop()`**：`disconnect`。

## 要在实现时钉死的约定

1. **四元数顺序**：Isaac `get_world_poses()` 返回 `(w,x,y,z)` 标量在前。Multiverse 的
   `quaternion` 字段顺序须与 server 回报的 `response_meta_data` 一致 —— 实现时用真实 server
   的 `response_meta_data` 校准一次顺序，**不靠猜**；如不一致则在拍平前做重排。
2. **prim 路径 → object 名**：USD 路径含 `/`。转换为合法 object 名（去掉开头 `/`，把 `/`
   换成 `_`），并保留 object 名 ↔ prim 路径的双向映射，便于调试与重扫对比。
3. **send_data 长度校验**：`update()` 中断言 `len(send_data) == 1 + 7 * N`，防止与握手声明错位。

## 错误处理

- **Multiverse-ClientPy submodule 缺失**（未 `git submodule update --init`）：`_bootstrap` 抛出
  带可读信息的错误，提示初始化 submodule。
- **Server 连不上**：`start()` 捕获并给出明确日志（含 host/port），不抛裸异常。
- **prim 在两帧间被删**：`get_world_poses()` 出错时触发一次 `rescan()` 自愈，再继续。
- **Isaac 未安装 / import 失败**：`isaac_compat` 抛出带可读信息的错误，指明需要 Isaac 运行时环境。
- **空集合**：root_paths 下没发现任何 Xform 时给 warn，不发布。

## 测试策略

- **单元测试（无需 Isaac，仅需 `pxr`）**：
  - `discover_xforms`：用 `Usd.Stage.CreateInMemory()` 构造含嵌套 Xform / 非 Xform 的 stage，
    断言返回路径与顺序。
  - send_data 拍平函数：纯函数，给定 (pos, quat) 数组断言扁平布局。
  - object 名转换 / 双向映射：纯函数单元测试。
- **集成测试（需 Isaac + 运行中的 multiverse_server）**：
  - `PoseReader` 在真实 Isaac 场景读位姿。
  - `ScenePublisher` 端到端 start/update/rescan/stop，用第二个订阅客户端验证收到的位姿正确。

## 范围外（YAGNI）

- 不做订阅 / 双向同步。
- 不做速度 / 关节状态发布。
- 不自动挂物理 step 回调（由用户手动 `update()`）。
- 不做纯 USD 后备读位姿路径（已选定思路 A）。
- 不修改上游 Multiverse-ClientPy。
