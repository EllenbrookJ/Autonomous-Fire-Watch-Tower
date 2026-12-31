# Documents

| File | What it is |
|---|---|
| [FireTower_Paper.pdf](FireTower_Paper.pdf) | The full paper on how FireTower was designed. Start here. |
| [FireTower_Master_Document.pdf](FireTower_Master_Document.pdf) | The full engineering reference, with all seven SysML diagrams |
| [Firewatch_ROS2_Prototype_Spec_and_Code.pdf](Firewatch_ROS2_Prototype_Spec_and_Code.pdf) | The ROS 2 design. The code in `src/` comes from here. |
| [running_ros2.md](running_ros2.md) | How to build and run the ROS 2 nodes |

## Where the documents and this repo differ

- The message types and scenario files printed in the paper are not the same as the ones here. The repo follows the ROS 2 spec.
- The paper and master document mention an optional YOLO person detector. It is not part of this repo.
- They also list the original Cameo project file, `Firewatch.mdzip`. This repo has an XML export and the diagrams instead, in [`mbse/`](../mbse).
- The documents describe the foundation version. The plan for the AI build is newer and lives in [`AI/`](../AI) and [`mbse/AI_BUILD.md`](../mbse/AI_BUILD.md). The roadmap in the main [README](../README.md#roadmap) replaces the one in the master document.
