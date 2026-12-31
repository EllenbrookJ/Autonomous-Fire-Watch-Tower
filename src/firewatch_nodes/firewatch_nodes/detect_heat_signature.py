import math
import random

import rclpy
from rclpy.node import Node

from fw_msgs.msg import PreprocessedFrame, HeatDetection
from .fw_trace import TraceWriter


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


class DetectHeatSignatureNode(Node):
    def __init__(self):
        super().__init__("fw_detect_heat_signature")

        self.declare_parameter("topic_in", "/fw/preprocess/out")
        self.declare_parameter("topic_out", "/fw/heat_signature/detection")
        self.declare_parameter("confidence_gain", 8.0)
        self.declare_parameter("confidence_bias", -4.0)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        self.sub = self.create_subscription(
            PreprocessedFrame,
            self.get_parameter("topic_in").value,
            self._cb,
            10,
        )
        self.pub = self.create_publisher(
            HeatDetection,
            self.get_parameter("topic_out").value,
            10,
        )

        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )

    def _cb(self, msg: PreprocessedFrame):
        gain = float(self.get_parameter("confidence_gain").value)
        bias = float(self.get_parameter("confidence_bias").value)

        raw = gain * float(msg.heat_norm) + bias
        conf = float(sigmoid(raw))

        out = HeatDetection()
        out.trace = msg.trace
        out.trace.header.stamp = self.get_clock().now().to_msg()
        out.heat_score = float(msg.heat_score)
        out.confidence = conf

        out.roi_x = random.uniform(0.0, 1.0)
        out.roi_y = random.uniform(0.0, 1.0)
        self.pub.publish(out)
        self.trace.emit(
            node=self.get_name(),
            stage="detection_out",
            topic=self.get_parameter("topic_out").value,
            trace_id=out.trace.trace_id,
            seq=int(out.trace.seq),
            t0_mono_ns=int(out.trace.t0_mono_ns),
        )

    def destroy_node(self):
        self.trace.close()
        super().destroy_node()


def main():
    rclpy.init()
    node = DetectHeatSignatureNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
