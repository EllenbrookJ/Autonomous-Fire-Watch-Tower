import rclpy
from rclpy.node import Node

from fw_msgs.msg import SensorEvent, PreprocessedFrame
from .fw_trace import TraceWriter


class PreprocessDataNode(Node):
    def __init__(self):
        super().__init__("fw_preprocess_data")

        self.declare_parameter("topic_in", "/fw/sensor_stream")
        self.declare_parameter("topic_out", "/fw/preprocess/out")
        self.declare_parameter("heat_min", 0.0)
        self.declare_parameter("heat_max", 1.0)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        self.sub = self.create_subscription(
            SensorEvent,
            self.get_parameter("topic_in").value,
            self._cb,
            10,
        )
        self.pub = self.create_publisher(
            PreprocessedFrame,
            self.get_parameter("topic_out").value,
            10,
        )

        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )

    def _cb(self, msg: SensorEvent):
        hmin = float(self.get_parameter("heat_min").value)
        hmax = float(self.get_parameter("heat_max").value)
        denom = max(hmax - hmin, 1e-6)
        heat_norm = (msg.heat_score - hmin) / denom
        heat_norm = max(0.0, min(1.0, float(heat_norm)))

        out = PreprocessedFrame()
        out.trace = msg.trace
        out.trace.header.stamp = self.get_clock().now().to_msg()
        out.heat_score = float(msg.heat_score)
        out.heat_norm = float(heat_norm)
        self.pub.publish(out)
        self.trace.emit(
            node=self.get_name(),
            stage="preprocess_out",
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
    node = PreprocessDataNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
