# Running the ROS 2 nodes

You need ROS 2 (Humble or Jazzy) and Colcon.

## Build

From the main folder of this repo:

```bash
colcon build --symlink-install
source install/setup.bash
```

## Run

Start each line in its own terminal. Run `source install/setup.bash` in each one first.

```bash
ros2 run firewatch_nodes net_emulator
ros2 run firewatch_nodes fw_monitor_orchestrator  --ros-args -p trace_path:=/tmp/fw_trace.jsonl
ros2 run firewatch_nodes fw_fire_event_detected   --ros-args -p trace_path:=/tmp/fw_trace.jsonl
ros2 run firewatch_nodes fw_estimate_location     --ros-args -p trace_path:=/tmp/fw_trace.jsonl
ros2 run firewatch_nodes fw_candidate_gate        --ros-args -p trace_path:=/tmp/fw_trace.jsonl -p conf_threshold:=0.8
ros2 run firewatch_nodes fw_detect_heat_signature --ros-args -p trace_path:=/tmp/fw_trace.jsonl
ros2 run firewatch_nodes fw_preprocess_data       --ros-args -p trace_path:=/tmp/fw_trace.jsonl
ros2 run firewatch_nodes fw_receive_sensor_stream --ros-args -p trace_path:=/tmp/fw_trace.jsonl
```

## Check the timing

```bash
python3 src/firewatch_nodes/firewatch_nodes/analyze_latency.py /tmp/fw_trace.jsonl
```

## Test a bad connection

This drops 10% of messages and adds about 30 ms of delay:

```bash
ros2 run firewatch_nodes net_emulator --ros-args -p loss_pct:=10.0 -p base_delay_ms:=30.0 -p jitter_ms:=10.0
```

## What to expect right now

Detection works from the sensor to the fire event. **Alerts will not finish yet.** The monitor waits for a reply from dispatch and from the public alert gateway, and those nodes are not in this repo. It will try three times and then log `Monitor failed (max retries reached)`. That is expected.

The missing nodes are:

| Node | Its job |
|---|---|
| `svc_dispatch_services` | Receives incidents and replies |
| `svc_public_alert_gateway` | Receives alerts, replies, and passes them on |
| `svc_erc` | Plays the emergency response coordinator |
| `svc_citizens` | Plays the people who get the alerts |

The alert results in the paper depend on these nodes, so you cannot repeat those tests from this repo until they are added.
