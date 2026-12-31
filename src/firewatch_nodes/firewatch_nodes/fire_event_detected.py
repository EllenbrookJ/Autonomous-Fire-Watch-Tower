import rclpy
from rclpy.node import Node

from fw_msgs.msg import LocationEstimate, FireEvent
from .fw_trace import TraceWriter


class FireEventDetectedNode(Node):
    """
    Converts LocationEstimate -> FireEventSignal boundary message.
    """
    def __init__(self):
        super().__init__("fw_fire_event_detected")

        self.declare_parameter("topic_in", "/fw/fire/location_estimate")
        self.declare_parameter("topic_out", "/fw/fire_event_signal")
        self.declare_parameter("default_severity", "suspected")
        self.declare_parameter("confirm_threshold", 0.95)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        self.sub = self.create_subscription(
            LocationEstimate,
            self.get_parameter("topic_in").value,
            self._cb,
            10,
        )
        self.pub = self.create_publisher(
            FireEvent,
            self.get_parameter("topic_out").value,
            10,
        )

        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )
        self.get_logger().info(
            f"FireEventDetected: {self.get_parameter('topic_in').value} -> {self.get_parameter('topic_out').value}"
        )

    def _cb(self, msg: LocationEstimate):
        out = FireEvent()
        out.trace = msg.trace
        out.trace.header.stamp = self.get_clock().now().to_msg()

        out.location = msg
        conf = float(msg.confidence)
        out.confidence = conf

        if conf >= float(self.get_parameter("confirm_threshold").value):
            out.severity = "confirmed"
        else:
            out.severity = str(self.get_parameter("default_severity").value)
        self.pub.publish(out)
        self.trace.emit(
            node=self.get_name(),
            stage="fire_event_signal_out",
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
    node = FireEventDetectedNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
