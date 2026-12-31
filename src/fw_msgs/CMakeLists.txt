cmake_minimum_required(VERSION 3.8)
project(fw_msgs)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(std_msgs REQUIRED)

rosidl_generate_interfaces(${PROJECT_NAME}
  "msg/TraceHeader.msg"
  "msg/SensorEvent.msg"
  "msg/PreprocessedFrame.msg"
  "msg/HeatDetection.msg"
  "msg/LocationEstimate.msg"
  "msg/FireEvent.msg"
  "msg/Ack.msg"
  "msg/IncidentRequest.msg"
  "msg/AlertRequest.msg"
  "msg/ERCNotify.msg"
  "msg/CitizenPushRequest.msg"
  "msg/ERCUpdate.msg"
  "msg/EvacuationOrder.msg"
  "msg/AllClear.msg"
  DEPENDENCIES std_msgs
)

ament_package()
