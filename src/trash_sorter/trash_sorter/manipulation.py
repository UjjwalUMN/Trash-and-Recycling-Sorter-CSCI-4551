import time
import rclpy
from rclpy.node import Node
from ros_gz_interfaces.msg import Contacts
from std_msgs.msg import Empty, String

TRASH = ('boot', 'orange', 'banana', 'can', 'bottle', 'cardboard')

def trashName(contact):
    names = (contact.collision1.name, contact.collision2.name)
    for name in names:
        for item in TRASH:
            if item in name:
                return item
    return None


class Manipulation(Node):

    def __init__(self):
        super().__init__('manipulation')
        self.create_subscription(Contacts, '/world/default/model/turtlebot3_waffle/link/shovel_link/sensor/shovel_lip_contact/contact', self.contactCallback, 10,)
        self.create_subscription(String, '/shovel/reset', self.resetCallback, 10)
        self.attachedTrash = None
        self.lastPublished = None
        self.get_logger().info('Listening on /world/default/model/turtlebot3_waffle/link/shovel_link/sensor/shovel_lip_contact/contact')

    def resetCallback(self, msg):
        self.attachedTrash = None
        self.get_logger().info('Ready for next item')

    def contactCallback(self, msg):
        if self.attachedTrash is not None:
            return

        for contact in msg.contacts:
            trash = trashName(contact)
            if trash is not None:
                time.sleep(0.2)
                self.lastPublished = self.create_publisher(Empty, f'/shovel/attach_{trash}', 10)
                self.lastPublished.publish(Empty())
                self.attachedTrash = trash
                self.get_logger().info(f'Attached {trash}')
                return


def main():
    rclpy.init()
    manipulation = Manipulation()
    rclpy.spin(manipulation)
    manipulation.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()