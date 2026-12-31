# AI build design

This page shows how AI fits into the FireTower system model. It is a plan. None of it is in the code or in `FireTower_SysML_Model.xml` yet, which both describe the foundation version.

![AI build diagram](8_ai_build.png)

## What changes in the model

| Where it is today | Foundation version | AI build |
|---|---|---|
| [Detect](2_detect_activity.png): Detect Heat Signature | Simple heat formula | Detection AI |
| [Detect](2_detect_activity.png): Valid Candidate? | Fixed 0.80 limit | Decision AI picks ignore, watch, send drone, or alert a person |
| [Evaluate trends](5_evaluate_trends_activity.png): Drone Subsystem | Collects flight data and reports trends | Also flies out to check a possible fire |
| [Monitor](4_monitor_activity.png): before alerts go out | No person involved | New step: a person confirms or rejects |
| [System context](7_system_context_block.png) | Sensors, system, alerts | Adds the decision step, the drone link and a review screen |

## What changes in the code

| File in `src/firewatch_nodes` | Change |
|---|---|
| `detect_heat_signature.py` | Replaced by a node that runs the smoke and heat models |
| `estimate_location.py` | Needs a real camera direction and a terrain map. One tower can see which way a fire is, but not how far away it is |
| `candidate_gate.py` | Replaced by the decision step |
| `fire_event_detected.py` | Uses "confirmed" only after the drone or a person has checked. Today any score of 0.95 or higher gets that label |
| `monitor_orchestrator.py` | Waits for a person before texting the public |

New messages are needed for the decision, the drone's task and the drone's answer.

## Proposed requirements

These are drafts. They add to the MR and SPE requirements in the [paper](../docs/FireTower_Paper.pdf).

| ID | Requirement |
|---|---|
| AI-01 | The system shall use trained models to look for smoke and heat in tower camera images. |
| AI-02 | The decision step shall choose one action for each possible fire: ignore, watch, send the drone, or alert a person. |
| AI-03 | The decision step shall record which inputs led to each choice. |
| AI-04 | The drone shall report fire, no fire, or cannot tell, with images. |
| AI-05 | The system shall alert a person without waiting for the drone when it is very sure or the drone cannot fly. |
| AI-06 | A "no fire" answer from the drone shall not stop the tower from watching that spot. |
| AI-07 | A person shall confirm a fire before any public alert is sent. |
| AI-08 | A certified or proven autopilot, not the AI, shall control flight and safety limits. |

**One current requirement has to change.** MR-05 throws away anything under the 0.80 limit. In the AI build, a lower score can still be worth a drone flight. That should help catch fires sooner without sending more false alarms to the public.

AI-07 also finishes the human check that SPE-04 already asks for.

## Order of work

1. Build better smoke and heat models
2. Run them in ROS 2
3. Add the decision step and the review screen
4. Add a simulated drone that gives a pretend answer
5. Train the drone model and test it in a flight simulator
6. Put it all on the real tower
