import time
import uuid
from dataclasses import dataclass, field
from typing import Dict

import rclpy
from rclpy.node import Node

from fw_msgs.msg import FireEvent, IncidentRequest, AlertRequest, CitizenPushRequest, Ack
from .fw_trace import TraceWriter


@dataclass
class MonitorState:
    trace_id: str
    seq: int
    t0_mono_ns: int
    incident_id: str
    alert_id: str
    severity: str
    confidence: float
    lat: float
    lon: float

    attempt: int = 0
    last_send_mono_ns: int = 0
    got_incident_ack: bool = False
    got_alert_ack: bool = False
    completed: bool = False
    created_mono_ns: int = field(default_factory=lambda: time.monotonic_ns())


class MonitorOrchestratorNode(Node):
    """
    Monitor use case control logic:
      - fork: pushIncident + createAlert
      - join: wait for incidentAck + alertAck
      - resend on timeout up to max_retries
    """
    def __init__(self):
        super().__init__("fw_monitor_orchestrator")

        self.declare_parameter("topic_fire_event_in", "/fw/fire_event_signal")
        self.declare_parameter("topic_push_incident", "/fw/alert/pushIncident")
        self.declare_parameter("topic_create_alert", "/fw/alert/createAlert")
        self.declare_parameter("topic_push_sms", "/fw/alert/pushSMS")
        self.declare_parameter("topic_push_app", "/fw/alert/pushApp")

        self.declare_parameter("topic_incident_ack", "/fw/alert/incidentAck")
        self.declare_parameter("topic_alert_ack", "/fw/alert/alertAck")

        self.declare_parameter("ack_timeout_ms", 500)
        self.declare_parameter("max_retries", 3)
        self.declare_parameter("allow_parallel_events", False)

        self.declare_parameter("run_id", "run_001")
        self.declare_parameter("scenario_id", "baseline")
        self.declare_parameter("trace_path", "")

        self.trace = TraceWriter(
            filepath=(self.get_parameter("trace_path").value or None),
            run_id=self.get_parameter("run_id").value,
            scenario_id=self.get_parameter("scenario_id").value,
        )

        self.pub_incident = self.create_publisher(
            IncidentRequest, self.get_parameter("topic_push_incident").value, 10
        )
        self.pub_alert = self.create_publisher(
            AlertRequest, self.get_parameter("topic_create_alert").value, 10
        )
        self.pub_sms = self.create_publisher(
            CitizenPushRequest, self.get_parameter("topic_push_sms").value, 10
        )
        self.pub_app = self.create_publisher(
            CitizenPushRequest, self.get_parameter("topic_push_app").value, 10
        )

        self.sub_fire = self.create_subscription(
            FireEvent, self.get_parameter("topic_fire_event_in").value, self._on_fire_event, 10
        )
        self.sub_inc_ack = self.create_subscription(
            Ack, self.get_parameter("topic_incident_ack").value, self._on_incident_ack, 10
        )
        self.sub_alert_ack = self.create_subscription(
            Ack, self.get_parameter("topic_alert_ack").value, self._on_alert_ack, 10
        )

        self.states: Dict[str, MonitorState] = {}
        self.timer = self.create_timer(0.05, self._check_timeouts)
        self.get_logger().info("fw_monitor_orchestrator started")

    def _on_fire_event(self, msg: FireEvent):
        trace_id = msg.trace.trace_id

        if (not bool(self.get_parameter("allow_parallel_events").value)) and self.states:
            self.get_logger().warn(f"Ignoring new fire event trace_id={trace_id} (busy)")
            return

        st = MonitorState(
            trace_id=trace_id,
            seq=int(msg.trace.seq),
            t0_mono_ns=int(msg.trace.t0_mono_ns),
            incident_id=f"INC-{uuid.uuid4().hex[:10]}",
            alert_id=f"ALT-{uuid.uuid4().hex[:10]}",
            severity=str(msg.severity),
            confidence=float(msg.confidence),
            lat=float(msg.location.lat),
            lon=float(msg.location.lon),
        )
        self.states[trace_id] = st

        self.trace.emit(
            node=self.get_name(),
            stage="fire_event_received",
            topic=self.get_parameter("topic_fire_event_in").value,
            trace_id=trace_id,
            seq=st.seq,
            t0_mono_ns=st.t0_mono_ns,
        )

        self._send_fork(st)

    def _send_fork(self, st: MonitorState):
        st.attempt += 1
        st.last_send_mono_ns = time.monotonic_ns()
        st.got_incident_ack = False
        st.got_alert_ack = False

        inc = IncidentRequest()
        inc.trace.header.stamp = self.get_clock().now().to_msg()
        inc.trace.header.frame_id = "tower"
        inc.trace.trace_id = st.trace_id
        inc.trace.t0_mono_ns = st.t0_mono_ns
        inc.trace.seq = st.seq
        inc.incident_id = st.incident_id
        inc.lat = st.lat
        inc.lon = st.lon
        inc.confidence = float(st.confidence)
        inc.severity = st.severity

        al = AlertRequest()
        al.trace = inc.trace
        al.alert_id = st.alert_id
        al.message = f"Fire {st.severity} at ({st.lat:.5f}, {st.lon:.5f}), conf={st.confidence:.2f}"
        al.severity = st.severity
        al.lat = st.lat
        al.lon = st.lon
        al.confidence = float(st.confidence)

        self.pub_incident.publish(inc)
        self.trace.emit(
            node=self.get_name(),
            stage="pushIncident_publish",
            topic=self.get_parameter("topic_push_incident").value,
            trace_id=st.trace_id,
            seq=st.seq,
            t0_mono_ns=st.t0_mono_ns,
        )

        self.pub_alert.publish(al)
        self.trace.emit(
            node=self.get_name(),
            stage="createAlert_publish",
            topic=self.get_parameter("topic_create_alert").value,
            trace_id=st.trace_id,
            seq=st.seq,
            t0_mono_ns=st.t0_mono_ns,
        )

        self.get_logger().info(
            f"[{st.trace_id}] Fork send attempt {st.attempt}/{int(self.get_parameter('max_retries').value)}"
        )

    def _on_incident_ack(self, msg: Ack):
        trace_id = msg.trace.trace_id
        st = self.states.get(trace_id)
        if not st or st.completed:
            return
        st.got_incident_ack = True

        self.trace.emit(
            node=self.get_name(),
            stage="incidentAck_received",
            topic=self.get_parameter("topic_incident_ack").value,
            trace_id=trace_id,
            seq=int(msg.trace.seq),
            t0_mono_ns=int(msg.trace.t0_mono_ns),
        )
        self._try_complete(st)

    def _on_alert_ack(self, msg: Ack):
        trace_id = msg.trace.trace_id
        st = self.states.get(trace_id)
        if not st or st.completed:
            return
        st.got_alert_ack = True

        self.trace.emit(
            node=self.get_name(),
            stage="alertAck_received",
            topic=self.get_parameter("topic_alert_ack").value,
            trace_id=trace_id,
            seq=int(msg.trace.seq),
            t0_mono_ns=int(msg.trace.t0_mono_ns),
        )
        self._try_complete(st)

    def _try_complete(self, st: MonitorState):
        if st.completed:
            return
        if st.got_incident_ack and st.got_alert_ack:
            st.completed = True

            sms = CitizenPushRequest()
            sms.trace.header.stamp = self.get_clock().now().to_msg()
            sms.trace.header.frame_id = "tower"
            sms.trace.trace_id = st.trace_id
            sms.trace.t0_mono_ns = st.t0_mono_ns
            sms.trace.seq = st.seq
            sms.channel = "sms"
            sms.incident_id = st.incident_id
            sms.message = f"ALERT: Possible wildfire near you. ({st.lat:.5f}, {st.lon:.5f})"
            app = CitizenPushRequest()
            app.trace = sms.trace
            app.channel = "app"
            app.incident_id = st.incident_id
            app.message = sms.message

            self.pub_sms.publish(sms)
            self.trace.emit(
                node=self.get_name(),
                stage="pushSMS_publish",
                topic=self.get_parameter("topic_push_sms").value,
                trace_id=st.trace_id,
                seq=st.seq,
                t0_mono_ns=st.t0_mono_ns,
            )

            self.pub_app.publish(app)
            self.trace.emit(
                node=self.get_name(),
                stage="pushApp_publish",
                topic=self.get_parameter("topic_push_app").value,
                trace_id=st.trace_id,
                seq=st.seq,
                t0_mono_ns=st.t0_mono_ns,
            )

            self.trace.emit(
                node=self.get_name(),
                stage="monitor_complete",
                topic="(internal)",
                trace_id=st.trace_id,
                seq=st.seq,
                t0_mono_ns=st.t0_mono_ns,
            )

            self.get_logger().info(f"[{st.trace_id}] Monitor complete (joined ACKs).")
            self.states.pop(st.trace_id, None)

    def _check_timeouts(self):
        if not self.states:
            return

        timeout_ns = int(float(self.get_parameter("ack_timeout_ms").value) * 1e6)
        max_retries = int(self.get_parameter("max_retries").value)

        now = time.monotonic_ns()
        for trace_id, st in list(self.states.items()):
            if st.completed:
                continue

            if st.got_incident_ack and st.got_alert_ack:
                self._try_complete(st)
                continue

            if st.last_send_mono_ns > 0 and (now - st.last_send_mono_ns) >= timeout_ns:
                if st.attempt < max_retries:
                    self.trace.emit(
                        node=self.get_name(),
                        stage="ack_timeout_resend",
                        topic="(internal)",
                        trace_id=st.trace_id,
                        seq=st.seq,
                        t0_mono_ns=st.t0_mono_ns,
                    )
                    self._send_fork(st)
                else:
                    self.trace.emit(
                        node=self.get_name(),
                        stage="monitor_failed_max_retries",
                        topic="(internal)",
                        trace_id=st.trace_id,
                        seq=st.seq,
                        t0_mono_ns=st.t0_mono_ns,
                    )
                    self.get_logger().error(f"[{st.trace_id}] Monitor failed (max retries reached). Dropping.")
                    self.states.pop(trace_id, None)

    def destroy_node(self):
        self.trace.close()
        super().destroy_node()


def main():
    rclpy.init()
    node = MonitorOrchestratorNode()
    try:
        rclpy.spin(node)
    finally:
        node.destroy_node()
        rclpy.shutdown()
