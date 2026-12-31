# FireTower

[![ROS 2: Humble or Jazzy](https://img.shields.io/badge/ROS%202-Humble%20%7C%20Jazzy-22314E)](docs/running_ros2.md)
[![Status: prototype](https://img.shields.io/badge/status-prototype-orange)](#where-the-project-stands)
[![Contributions welcome](https://img.shields.io/badge/contributions-welcome-brightgreen)](CONTRIBUTING.md)

**FireTower is an autonomous fire watch tower. It watches a forest on its own and warns people when something looks wrong.** It looks for signs of fire, scores how sure it is, estimates where the problem is, and sends an alert.

It is a working prototype that runs in simulation. There is no physical tower yet, and there is plenty left to build, so ideas and help are welcome.

![3D view of FireTower with a drone, trees and a small fire](docs/images/firewatch_3d.png)

**Jump to:** [What it does](#what-it-does) · [How it works](#how-it-works) · [Get started](#get-started) · [Status](#where-the-project-stands) · [Results](#smoke-detector-results) · [Roadmap](#roadmap) · [Help out](#help-out)

## What it does

FireTower is designed to:

- **Spot wildfires early** from smoke and heat
- **Find dry spots** where a fire is more likely to start
- **Help search for lost hikers**, including someone waving for help
- **Flag signs of illegal hunting** for a ranger to check

FireTower only points things out. A person always makes the final call.

## How it works

```mermaid
flowchart LR
    A[Sensor data] --> B[Clean up]
    B --> C[Score the heat]
    C --> D{Confidence<br/>0.80 or higher?}
    D -- No --> X[Ignore]
    D -- Yes --> E[Estimate location]
    E --> F[Fire event]
    F --> G[Monitor]
    G --> H[Dispatch]
    G --> I[Public alerts]
```

The detection steps and the monitor are small ROS 2 programs that pass messages to each other. The monitor sends each alert, waits for a reply, and tries again if it does not get one. A network emulator can drop or delay messages to show what happens on a bad connection.

The full design is in the [paper](docs/FireTower_Paper.pdf).

## Get started

```bash
git clone https://github.com/EllenbrookJ/Autonomous-Fire-Watch-Tower.git
cd Autonomous-Fire-Watch-Tower
```

| I want to... | Do this |
|---|---|
| See the tower in 3D | Open `web/firewatch_3d.html` in a browser. Drag to look around, scroll to zoom. |
| Look for fire in a video | Run the two commands below |
| Train the smoke detector | Open the notebook in Google Colab ([guide](ml/README.md)) |
| Run the ROS 2 nodes | Follow the [ROS 2 guide](docs/running_ros2.md) |

```bash
pip install opencv-python numpy
python vision/fire_detection.py --source my_video.mp4
```

Leave off `--source` to use your webcam. Press Q to quit.

## What is in the repo

| Folder | What is in it |
|---|---|
| [`src/`](src) | ROS 2 packages: the message types and the nodes |
| [`scenarios/`](scenarios) | Settings for normal, lossy and delayed network tests |
| [`vision/`](vision) | Camera scripts for fire, smoke, dry spots and waving hikers |
| [`ml/`](ml) | The smoke detector notebook and its results |
| [`web/`](web) | A 3D view of the tower and its blueprints |
| [`mbse/`](mbse) | The SysML diagrams and model file |
| [`docs/`](docs) | The paper, the master document and the guides |

## Where the project stands

| Part | Status |
|---|---|
| System design (SysML model) | Done, see the [diagrams](mbse) |
| ROS 2 detection and monitor nodes | Starter version, using made-up sensor data |
| Dispatch, public alert, emergency coordinator and citizen nodes | **Needed.** Alerts cannot finish without them |
| Camera scripts | Working prototypes, not connected to ROS 2 |
| Smoke detector | Trained and tested on real photos, not connected to ROS 2 |
| Real tower and sensors | Not started |

## Smoke detector results

FireTower started with a simple color rule for smoke. The newest work replaces it with a trained model. Both were tested on 20 fires the model had never seen, using photos from real tower cameras.

| At the 0.80 alert level | Color rule | Trained model (M3) |
|---|---|---|
| Alerts that were really smoke | 55% | 99% |
| False alarms per camera, per day | 505 | 4 |
| Smoke photos caught | 41% | 20% |
| Fires caught at all | 45% | 60% |
| Average time to catch a fire | 2.6 minutes | 15.1 minutes |

The trained model gives far fewer false alarms and catches more fires, but it is slow. Catching smoke in the first few minutes is the biggest problem left to solve. The [smoke detector page](ml/README.md) has more.

## Roadmap

**Next**
- [ ] Write the four missing service nodes so an alert can go all the way through
- [ ] Connect the smoke detector and camera scripts to ROS 2
- [ ] Catch smoke sooner by training on more fires with sharper images

**After that**
- [ ] Combine heat, smoke and sound before raising an alert
- [ ] Build a web page where a person can review and approve alerts
- [ ] Test with one real thermal camera and one normal camera
- [ ] Make the network emulator act more like a real cell signal in the mountains

**Later**
- [ ] Set up a real tower and test it in the field

## Help out

You do not need to be an expert, and you do not need to know every part of the project. Bug reports, ideas, code and clearer instructions all help.

- **Found a problem or have an idea?** Open an issue.
- **Want to change something?** Read [CONTRIBUTING.md](CONTRIBUTING.md), then send a pull request.
- **Not sure where to start?** Pick anything under "Next" in the roadmap.

Please follow the [code of conduct](CODE_OF_CONDUCT.md).

## Using this project

Copyright 2026 Joshua Ellenbrook. All rights reserved.

You are welcome to read the code, run it to try it out, and send in changes. Please open an issue and ask before using any of it in your own project.

The wildfire photos in the notebook are courtesy of [HPWREN](https://www.hpwren.ucsd.edu/FIgLib/), University of California San Diego. They are under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/), for non-commercial use only. See [NOTICE](NOTICE) for the full details.

## Credit

Created by Joshua Ellenbrook. To cite the project, use the "Cite this repository" button on GitHub.

FireTower is a design exercise by one person. The U.S. Forest Service appears in the documents only as an example customer, and ACME Mission Systems is a made-up company. No school, agency or company took part in this project or endorses it.

## Safety

FireTower is a research prototype, provided as is, with no warranty. Do not rely on it to protect people or property.
