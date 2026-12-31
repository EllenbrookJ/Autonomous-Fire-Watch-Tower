import rclpy
from rclpy.node import Node

from fw_msgs.msg import HeatDetection
from .fw_trace import TraceWriter


class CandidateGateNode(Node):
    def __init__(self):
        super().__init__("fw_candidate_gate")

        self.declare_parameter("topic_in", "/fw/heat_signature/detection")
        self.declare_parameter("topic_out", "/fw/candidate/valid")
        self.declare_parameter("conf_threshold", 0.8)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        self.sub = self.create_subscription(
            HeatDetection,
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

    def _cb(self, msg: HeatDetection):
        thr = float(self.get_parameter("conf_threshold").value)
        if float(msg.confidence) < thr:
            return

        out = HeatDetection()
        out.trace = msg.trace
        out.trace.header.stamp = self.get_clock().now().to_msg()
        out.heat_score = float(msg.heat_score)
        out.confidence = float(msg.confidence)
        out.roi_x = float(msg.roi_x)
        out.roi_y = float(msg.roi_y)
        self.pub.publish(out)
        self.trace.emit(
            node=self.get_name(),
            stage="candidate_valid",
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
    node = CandidateGateNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
