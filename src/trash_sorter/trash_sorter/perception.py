import math
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from tf2_ros import TransformException
from tf2_ros.buffer import Buffer
from tf2_ros.transform_listener import TransformListener
from geometry_msgs.msg import Pose, PoseArray
import cv2 as cv

# Each color: (lowest R, G, B), (highest R, G, B), corresponding bin
# The range is to account for lighting and shadows
# 30's are to account for noise
COLOR_TO_BIN = {
    'red':     ((90, 0, 0), (255, 30, 30), 'landfill'),     # boot
    'green':   ((0, 90, 0), (30, 255, 30), 'compost'),      # banana, orange
    'blue':    ((0, 0, 90), (30, 30, 255), 'recycling'),    # cans
    'magenta': ((90, 0, 90), (255, 30, 255), 'paper'),      # cardboard
}

# This function was made with the help of this tutorial: https://pyimagesearch.com/2021/02/22/opencv-connected-component-labeling-and-analysis/
# This function differentiates between two trash objects of the same color present within a single image
# and it finds each distinct objects bottom most pixel, where it touches the table, to pass into
# getPosition
def differentiateObjects(image, low, high):
    thresh = cv.inRange(image, np.array(low), np.array(high))
    output = cv.connectedComponentsWithStats(thresh, 4, cv.CV_32S)
    (numLabels, labels, stats, centroids) = output

    items = []

    for i in range(1, numLabels):
        x = stats[i, cv.CC_STAT_LEFT]
        y = stats[i, cv.CC_STAT_TOP]
        h = stats[i, cv.CC_STAT_HEIGHT]
        w = stats[i, cv.CC_STAT_WIDTH]
        area = stats[i, cv.CC_STAT_AREA]

        if area > 20: # to account for stray pixels
            midCol = x + w / 2 
            bottomRow = y + h - 1
            bottomCenterPixel = (midCol, bottomRow) # the bottom center pixel of the trash object (where it touches the table)
            items.append(bottomCenterPixel)

    return items




def getPosition(u, v, width, height):
    # Camera geometry: focal length f (pixels) and principal point (x, y)
    # This source helped with the math: https://learnopencv.com/approximate-focal-length-for-webcams-and-cell-phone-cameras/
    f = (width / 2) / np.tan(1.02974 / 2) # FOV = 1.02974 from waffle model.sdf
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

# This method was created with the help of this tutorial: https://automaticaddison.com/how-to-create-a-tf-listener-using-ros-2-and-python/
def eulerFromQuaternion(x, y, z, w):
    t0 = 2.0 * (w * x + y * z)
    t1 = 1.0 - 2.0 * (x * x + y * y)
    rollX = math.atan2(t0, t1)
      
    t2 = 2.0 * (w * y - z * x)
    t2 = 1.0 if t2 > +1.0 else t2
    t2 = 1.0 if t2 < -1.0 else t2
    pitchY = math.asin(t2)
     
    t3 = 2.0 * (w * z + x * y)
    t4 = 1.0 - 2.0 * (y * y + z * z)
    yawZ = math.atan2(t3, t4)
     
    return rollX, pitchY, yawZ # in radians

# rotation about Z (up and down) using basic Z rotation matrix
def rotateZ(theta):
    R_z = np.array([[math.cos(theta), -math.sin(theta), 0], 
                   [math.sin(theta), math.cos(theta), 0],
                   [0, 0, 1]])
    return R_z

class Perception(Node):

    def __init__(self):
        super().__init__('perception')
        self.create_subscription(Image, '/camera/image_raw', self.imageCallback, 10)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # publishers
        self.publisherLandfill = self.create_publisher(PoseArray, '/trash/landfill', 10)
        self.publisherCompost = self.create_publisher(PoseArray, '/trash/compost', 10)
        self.publisherRecycle = self.create_publisher(PoseArray, '/trash/recycling', 10)
        self.publisherPaper = self.create_publisher(PoseArray, '/trash/paper', 10)

    # converts position relative to robot (F1), to a position (x, y) in odom (F0)
    # based on on_timer() from Addison's tutorial (linked above)
    def toFixedFrame(self, forward, left):
        from_frame_rel = 'base_footprint'
        to_frame_rel = 'odom'

        trans = None
     
        try:
            now = rclpy.time.Time()
            trans = self.tf_buffer.lookup_transform(
                        to_frame_rel,
                        from_frame_rel,
                        now)
        except TransformException as ex:
            self.get_logger().info(
                f'Could not transform {to_frame_rel} to {from_frame_rel}: {ex}')
            return None

        currentX = trans.transform.translation.x
        currentY = trans.transform.translation.y
        currentZ = trans.transform.translation.z
        roll, pitch, yaw = eulerFromQuaternion( # since flat surface, the roll and pitch are 0 and not used
            trans.transform.rotation.x,
            trans.transform.rotation.y,
            trans.transform.rotation.z,
            trans.transform.rotation.w)
        currentYaw = yaw

        # Rigid motion from the robot frame F1 (base_footprint) to the fixed frame
        # F0 (odom): p0 = R01 p1 + d01.
        R01 = rotateZ(currentYaw)                   
        d01 = np.array([currentX, currentY, currentZ])
        p1 = np.array([forward, left, 0.0])  
        p0 = R01 @ p1 + d01

        return p0


    def imageCallback(self, msg):
        image = np.frombuffer(msg.data, dtype=np.uint8).reshape(msg.height, msg.width, 3) 
        # convert msg data into a matrix representation of an Image with RGB pixels

        for color, (low, high, binName) in COLOR_TO_BIN.items():
            poseArray = PoseArray()
            poseArray.header.stamp = msg.header.stamp
            poseArray.header.frame_id = 'odom'

            for u, v in differentiateObjects(image, low, high):
                position = getPosition(u, v, msg.width, msg.height)
                if position is not None:
                    fixed = self.toFixedFrame(position[0], position[1])
                    # for testing
                    if fixed is not None:
                        # self.get_logger().info(
                        # f'{color} -> {binName} bin: odom ({fixed[0]:.2f}, {fixed[1]:.2f})')
                        pose = Pose()
                        pose.position.x = fixed[0]
                        pose.position.y = fixed[1]
                        poseArray.poses.append(pose)

            if binName == 'landfill':
                self.publisherLandfill.publish(poseArray)
            elif binName == 'compost':
                self.publisherCompost.publish(poseArray)
            elif binName == 'recycling':
                        self.publisherRecycle.publish(poseArray)
            elif binName == 'paper':
                        self.publisherPaper.publish(poseArray)


            # for testing
            for p in poseArray.poses:
                self.get_logger().info(f'Publishing /trash/{binName} ({color}): {p.position.x:.2f}, {p.position.y:.2f}')



def main():
    rclpy.init()
    perception = Perception()
    rclpy.spin(perception)
    perception.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()
