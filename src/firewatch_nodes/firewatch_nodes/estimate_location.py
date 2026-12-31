import rclpy
from rclpy.node import Node

from fw_msgs.msg import HeatDetection, LocationEstimate
from .fw_trace import TraceWriter


class EstimateLocationNode(Node):
    def __init__(self):
        super().__init__("fw_estimate_location")

        self.declare_parameter("topic_in", "/fw/candidate/valid")
        self.declare_parameter("topic_out", "/fw/fire/location_estimate")

        self.declare_parameter("origin_lat", 37.0)
        self.declare_parameter("origin_lon", -122.0)
        self.declare_parameter("lat_span_deg", 0.1)
        self.declare_parameter("lon_span_deg", 0.1)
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
            LocationEstimate,
            self.get_parameter("topic_out").value,
            10,
        )

        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )

    def _cb(self, msg: HeatDetection):
        origin_lat = float(self.get_parameter("origin_lat").value)
        origin_lon = float(self.get_parameter("origin_lon").value)
        lat_span = float(self.get_parameter("lat_span_deg").value)
        lon_span = float(self.get_parameter("lon_span_deg").value)

        lat = origin_lat + (float(msg.roi_y) - 0.5) * lat_span
        lon = origin_lon + (float(msg.roi_x) - 0.5) * lon_span

        out = LocationEstimate()
        out.trace = msg.trace
        out.trace.header.stamp = self.get_clock().now().to_msg()
        out.lat = float(lat)
        out.lon = float(lon)
        out.confidence = float(msg.confidence)
        self.pub.publish(out)
        self.trace.emit(
            node=self.get_name(),
            stage="location_estimate_out",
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
    node = EstimateLocationNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
