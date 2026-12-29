#!/usr/bin/env python3
"""ROS node: connects the myCobot arm to the app's Firestore document.

Parameters (private, e.g. ``_robot_host:=192.168.1.106``):
  ~robot_host   IP address of the arm in Wi-Fi mode (default: $ESRA_ROBOT_HOST)
  ~robot_port   socket port of the arm (default 9000)
  ~serial_port  use a USB connection instead, e.g. /dev/ttyACM0
  ~credentials  Firebase service-account key file (default: $GOOGLE_APPLICATION_CREDENTIALS)

Publishes every received message and every behaviour start/end on ``esra/events`` (std_msgs/String).
"""

import os

import rospy
from std_msgs.msg import String

from esra_robot.controller import Controller, go_idle
from esra_robot.firestore_channel import FirestoreChannel


def connect_robot():
    serial_port = rospy.get_param("~serial_port", "")
    if serial_port:
        from pymycobot import MyCobot

        rospy.loginfo("connecting to the arm via %s", serial_port)
        return MyCobot(serial_port, 115200)
    from pymycobot import MyCobotSocket

    host = rospy.get_param("~robot_host", os.environ.get("ESRA_ROBOT_HOST", ""))
    if not host:
        raise rospy.ROSInitException("set ~robot_host or ESRA_ROBOT_HOST (or ~serial_port)")
    port = int(rospy.get_param("~robot_port", 9000))
    rospy.loginfo("connecting to the arm at %s:%d", host, port)
    return MyCobotSocket(host, port)


def main():
    rospy.init_node("esra")
    events = rospy.Publisher("esra/events", String, queue_size=20)

    robot = connect_robot()
    channel = FirestoreChannel(rospy.get_param("~credentials", None))
    controller = Controller(robot, channel, on_event=lambda event: events.publish(event))

    controller.start("startup", go_idle)
    channel.listen(controller.handle_message)
    rospy.loginfo("ESRA is listening")

    def shutdown():
        channel.close()
        controller.shutdown()

    rospy.on_shutdown(shutdown)
    rospy.spin()


if __name__ == "__main__":
    try:
        main()
    except rospy.ROSInterruptException:
        pass
