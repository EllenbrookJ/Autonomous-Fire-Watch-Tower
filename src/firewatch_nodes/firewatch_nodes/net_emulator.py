import copy
import heapq
import random
import time
from dataclasses import dataclass
from typing import Any, List, Tuple, Type

import rclpy
from rclpy.node import Node

from fw_msgs.msg import Ack, IncidentRequest, AlertRequest


@dataclass
class ScheduledPublish:
    due_mono_ns: int
    publisher: Any
    msg: Any


class NetEmulatorNode(Node):
    def __init__(self):
        super().__init__("net_emulator")

        self.declare_parameter("loss_pct", 0.0)
        self.declare_parameter("base_delay_ms", 0.0)
        self.declare_parameter("jitter_ms", 0.0)
        self.declare_parameter("flush_period_ms", 5.0)

        # Extend this list to match the full topic contract.
        self.bridges: List[Tuple[str, str, Type]] = [
            ("/fw/alert/pushIncident", "/net/fw/alert/pushIncident", IncidentRequest),
            ("/net/fw/alert/incidentAck", "/fw/alert/incidentAck", Ack),
            ("/fw/alert/createAlert", "/net/fw/alert/createAlert", AlertRequest),
            ("/net/fw/alert/alertAck", "/fw/alert/alertAck", Ack),
        ]

        self._queue: List[Tuple[int, int, ScheduledPublish]] = []
        self._counter = 0

        self._setup_bridges()

        flush_period = float(self.get_parameter("flush_period_ms").value) / 1000.0
        self.timer = self.create_timer(flush_period, self._flush_due)

        self.get_logger().info(
            "net_emulator started with "
            f"loss={self.get_parameter('loss_pct').value}% "
            f"delay={self.get_parameter('base_delay_ms').value}ms "
            f"jitter={self.get_parameter('jitter_ms').value}ms"
        )

    def _setup_bridges(self):
        for in_topic, out_topic, msg_type in self.bridges:
            pub = self.create_publisher(msg_type, out_topic, 10)

            def make_cb(_pub, _in, _out):
                def _cb(msg):
                    self._handle_msg(_pub, msg, _in, _out)
                return _cb

            self.create_subscription(msg_type, in_topic, make_cb(pub, in_topic, out_topic), 10)
            self.get_logger().info(f"Bridge: {in_topic} -> {out_topic} ({msg_type.__name__})")

    def _handle_msg(self, pub, msg, in_topic: str, out_topic: str):
        loss_pct = float(self.get_parameter("loss_pct").value)
        if loss_pct > 0.0 and random.random() < (loss_pct / 100.0):
            return

        base_delay_ms = float(self.get_parameter("base_delay_ms").value)
        jitter_ms = float(self.get_parameter("jitter_ms").value)
        jitter = random.uniform(-jitter_ms, jitter_ms) if jitter_ms > 0.0 else 0.0
        total_delay_ms = max(0.0, base_delay_ms + jitter)

        due = time.monotonic_ns() + int(total_delay_ms * 1e6)
        msg_copy = copy.deepcopy(msg)

        sp = ScheduledPublish(due_mono_ns=due, publisher=pub, msg=msg_copy)
        self._counter += 1
        heapq.heappush(self._queue, (due, self._counter, sp))

    def _flush_due(self):
        now = time.monotonic_ns()
        while self._queue and self._queue[0][0] <= now:
            _, _, sp = heapq.heappop(self._queue)
            sp.publisher.publish(sp.msg)


def main():
    rclpy.init()
    node = NetEmulatorNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
