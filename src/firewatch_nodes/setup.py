from setuptools import setup
package_name = "firewatch_nodes"
setup(
    name=package_name,
    version="0.0.1",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/firewatch_nodes"]),
        ("share/firewatch_nodes", ["package.xml"]),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    entry_points={
        "console_scripts": [
            "fw_receive_sensor_stream = firewatch_nodes.receive_sensor_stream:main",
            "fw_preprocess_data = firewatch_nodes.preprocess_data:main",
            "fw_detect_heat_signature = firewatch_nodes.detect_heat_signature:main",
            "fw_candidate_gate = firewatch_nodes.candidate_gate:main",
            "fw_estimate_location = firewatch_nodes.estimate_location:main",
            "fw_fire_event_detected = firewatch_nodes.fire_event_detected:main",
            "fw_monitor_orchestrator = firewatch_nodes.monitor_orchestrator:main",
            "net_emulator = firewatch_nodes.net_emulator:main",
        ],
    },
)
