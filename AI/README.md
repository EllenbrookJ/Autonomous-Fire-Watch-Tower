# AI

This folder is where the AI side of FireTower will grow. Right now it holds the plan. Models, tests and notes will be added over time.

## Two versions of FireTower

| | Foundation version (now) | AI build (planned) |
|---|---|---|
| **Goal** | Get the pipeline working and build the machine learning models | Put AI in charge of spotting, deciding and checking |
| **Finding fire** | A simple heat formula in ROS 2, plus a trained smoke model that runs on its own | Trained smoke and heat models running in the tower |
| **Deciding** | One rule: pass anything scored 0.80 or higher | An AI step that weighs smoke, heat, weather and recent images |
| **Checking** | None | The drone flies over and takes a closer look |
| **Final say** | Meant to be a person, but that step is not built yet | A person confirms before any public alert |

The foundation version comes first because the AI build depends on it. The finished physical tower will run the AI build.

![How the AI build works](../mbse/8_ai_build.png)

## The three AI jobs

**1. Detection AI: is that smoke?** The tower's cameras feed trained models that look for smoke and heat. The first smoke model is already in [`ml/`](../ml). It gives few false alarms but is still too slow.

**2. Decision AI: what happens next?** This step combines what the models see with weather and the last few images. It then picks one action: ignore it, keep watching, send the drone, or alert a person right away. It should be a small model that can show why it made each choice.

**3. Drone AI: is it really a fire?** The drone flies to the spot and a second model checks its color and heat cameras. It answers fire, no fire, or cannot tell.

## How it fits together

| Part | What changes |
|---|---|
| **Tower** | Runs the detection and decision models on a small onboard computer, so it still works when the network is down |
| **Cameras** | Send live color and heat images to the models, along with the direction they are pointing |
| **Drone** | Gets a location to check, flies there, and sends back its answer with photos |
| **Alerts** | Wait for a person to confirm before anything goes to the public |

## Rules the AI has to follow

- **A person decides.** AI never sends a public alert by itself.
- **AI does not fly the drone.** A proven autopilot handles flying, with fixed limits for battery, wind and no-fly areas. AI picks where to look and judges what the drone sees.
- **"The drone saw nothing" does not mean it is safe.** Trees and smoke can hide a fire, so the tower keeps watching.
- **If the drone cannot fly, a person is told right away.**
- **Every choice is saved,** with the images and scores behind it.

## What goes in this folder

- Trained models, or links to them if the files are large
- Test results for each model
- The decision step and its tests
- The drone model and its tests

The training notebook stays in [`ml/`](../ml). The design details are in [`mbse/AI_BUILD.md`](../mbse/AI_BUILD.md).
