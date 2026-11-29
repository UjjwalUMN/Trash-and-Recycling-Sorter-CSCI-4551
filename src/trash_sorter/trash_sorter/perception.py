import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image

# Each color: (lowest R, G, B), (highest R, G, B)
# The range is to account for lighting and shadows
COLORS = {
    'red':     ((60, 0, 0), (255, 50, 50)),
    'green':   ((0, 60, 0), (50, 255, 50)),
    'blue':    ((0, 0, 60), (50, 50, 255)),
    'magenta': ((60, 0, 60), (255, 50, 255)),
}


def getPosition(u, v, width, height):
    # Camera geometry: focal length f (pixels) and principal point (x, y)
    f = (width / 2) / np.tan(1.02974 / 2) # FOV = 1.02074 from waffle model.sdf
    x = width / 2
    y = height / 2
    if (v - y) <= 0: # prevent /0 and negative distances
        return None

    # The position values were found from the turtlebot3_waffle.urdf file
    # Perspective projection x = fX/Z, y = fY/Z, solved for Z and X
    Z = f * 0.117 / (v - y)   # distance in front of the camera, 0.117 meters above table
    X = (u - x) * Z / f       # distance to the right of the camera

    # account for camera position relative to center of robot
    # camera is 0.069 in front and -0.047 to the left of robots center
    forward = 0.069 + Z
    left = -0.047 - X

    return forward, left


class Perception(Node):

    def __init__(self):
        super().__init__('perception')
        self.create_subscription(Image, '/camera/image_raw', self.image_callback, 10)

    def image_callback(self, msg):
        image = np.frombuffer(msg.data, np.uint8).reshape(msg.height, msg.width, 3)

        for color, (low, high) in COLORS.items():
            mask = np.all((image >= low) & (image <= high), axis=2)
            rows, cols = np.nonzero(mask)
            if len(cols) > 0:
                # Bottom-centre of the item = where it touches the table
                position = getPosition(cols.mean(), rows.max(), msg.width, msg.height)
                if position is not None:
                    forward, left = position
                    # for testing
                    self.get_logger().info(
                        f'{color}: {forward} m ahead, {left} m left of the robot')


def main():
    rclpy.init()
    rclpy.spin(Perception())
    rclpy.shutdown()


if __name__ == '__main__':
    main()