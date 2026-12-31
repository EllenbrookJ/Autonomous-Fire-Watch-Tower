import time
import uuid
import random

import rclpy
from rclpy.node import Node

from fw_msgs.msg import SensorEvent, TraceHeader
from .fw_trace import TraceWriter


class ReceiveSensorStreamNode(Node):
    def __init__(self):
        super().__init__("fw_receive_sensor_stream")
        self.declare_parameter("topic_out", "/fw/sensor_stream")
        self.declare_parameter("rate_hz", 10.0)
        self.declare_parameter("heat_baseline", 0.2)
        self.declare_parameter("heat_spike_prob", 0.05)
        self.declare_parameter("heat_spike_min", 0.8)
        self.declare_parameter("heat_spike_max", 1.0)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        topic_out = self.get_parameter("topic_out").value
        rate_hz = float(self.get_parameter("rate_hz").value)
        self.pub = self.create_publisher(SensorEvent, topic_out, 10)
        self.seq = 0
        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )

        period = 1.0 / max(rate_hz, 0.1)
        self.timer = self.create_timer(period, self._tick)
        self.get_logger().info(f"Publishing SensorEvent on {topic_out} at {rate_hz} Hz")
    def _tick(self):
        self.seq += 1
        now_ros = self.get_clock().now().to_msg()
        t0 = time.monotonic_ns()

        th = TraceHeader()
        th.header.stamp = now_ros
        th.header.frame_id = "tower"
        th.trace_id = str(uuid.uuid4())
        th.t0_mono_ns = t0
        th.seq = self.seq

        heat = float(self.get_parameter("heat_baseline").value)
        if random.random() < float(self.get_parameter("heat_spike_prob").value):
            heat = random.uniform(
                float(self.get_parameter("heat_spike_min").value),
                float(self.get_parameter("heat_spike_max").value),
            )

        msg = SensorEvent()
        msg.trace = th
        msg.heat_score = heat
        msg.smoke_score = random.uniform(0.0, 0.3)
        msg.wind_mps = random.uniform(0.0, 12.0)
        msg.sensor_noise = random.uniform(0.0, 0.05)

        self.pub.publish(msg)
        self.trace.emit(
            node=self.get_name(),
            stage="sensor_ingest",
            topic=self.get_parameter("topic_out").value,
            trace_id=msg.trace.trace_id,
            seq=int(msg.trace.seq),
            t0_mono_ns=int(msg.trace.t0_mono_ns),
        )

    def destroy_node(self):
        self.trace.close()
        super().destroy_node()
def main():
    rclpy.init()
    node = ReceiveSensorStreamNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
