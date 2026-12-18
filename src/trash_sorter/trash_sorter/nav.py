import math
import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator, TaskResult
from geometry_msgs.msg import PoseStamped, PoseArray
from rclpy.node import Node
import time
from std_msgs.msg import Empty, Float64, String

# Bin coordinates
BINS = {
   "comp": (0.414, -3.29),
   "recycle": (-3.09, -2.03),
   "trash": (-7.34, -0.305),
   "paper": (-11.6, 1.11)
}

# dictionary to store messages
trash = {}

class Navigation(BasicNavigator):
    def __init__(self):
        super().__init__('navigation')
        # Shovel angle publisher
        self.angle_pub = self.create_publisher(Float64,'/shovel/angle',10)


        # Manipulation reset publisher
        self.reset_pub = self.create_publisher(String,'/shovel/reset',10)


        # perception subs
        self.trashSub = self.create_subscription(PoseArray, '/trash/trash', trash_callback, 10)
        self.compSub = self.create_subscription(PoseArray, '/trash/compost', comp_callback, 10)
        self.paperSub = self.create_subscription(PoseArray, '/trash/paper', paper_callback, 10)
        self.recycleSub = self.create_subscription(PoseArray, '/trash/recycling', recycle_callback, 10)

def trash_callback(msg):
   trash['trash'] = msg

def comp_callback(msg):
   trash['comp'] = msg

def recycle_callback(msg):
   trash['recycle'] = msg

def paper_callback(msg):
   trash['paper'] = msg

def create_pose(navigator, x, y, yaw=0.0):
   pose = PoseStamped()
   pose.header.frame_id = 'map'
   pose.header.stamp = navigator.get_clock().now().to_msg()

   pose.pose.position.x = x
   pose.pose.position.y = y

   # need to use yaw for orientation
   pose.pose.orientation.z = math.sin(yaw / 2)
   pose.pose.orientation.w = math.cos(yaw / 2)

   return pose


def go_to(navigator, x, y, yaw=0.0):
   # pass in yaw
   goal = create_pose(navigator, x, y, yaw)

   print(f"Going to ({x}, {y})")

   navigator.goToPose(goal)

   while not navigator.isTaskComplete():
       pass

   # print more specific result
   result = navigator.getResult()      
   if result != TaskResult.SUCCEEDED:  
       print(f"Failed: {result}")      
       return False                    

   print("Arrived")
   return True    
               
# manipulation methods
def shovel_up(angle_pub):
   print("Raising shovel")
   msg = Float64()
   msg.data = 0.4
   angle_pub.publish(msg)
   time.sleep(1.5)


def shovel_down(angle_pub):
   print("Lowering shovel")
   msg = Float64()
   msg.data = 0.0
   angle_pub.publish(msg)
   time.sleep(1.5)


def drop_object(obj, detach_publishers):
   print(f"Detaching {obj}")
   msg = Empty()
   detach_publishers[obj].publish(msg)
   time.sleep(1.0)


def reset_manipulation(reset_pub):
   print("Resetting manipulation")
   msg = String()
   msg.data = "reset"
   reset_pub.publish(msg)
   time.sleep(0.5)


# perception methods
def nearest_item(trash, x, y):
   nearest = None
   distance = None


   for bin in trash:
       for pose in trash[bin].poses:
           itemX = pose.position.x
           itemY = pose.position.y
           dist = math.hypot(itemX - x, itemY - y)


           if distance is None or dist <= distance:
               distance = dist
               nearest = (itemX, itemY, bin)


   return nearest

def wait(navigator, seconds):
    end = time.time() + seconds
    while time.time() < end:
        rclpy.spin_once(navigator, timeout_sec=0.1)




def main():
    rclpy.init()
    navigator = Navigation()


    # Detach publishers for each object
    detach_publishers = {}


    object_names = [
        "banana", "orange", "bottle",
        "can", "boot", "cardboard"
    ]


    for obj in object_names:
        detach_publishers[obj] = navigator.create_publisher(
            Empty,
            f'/shovel/detach_{obj}',
            10
        )


    # Wait for publishers to connect
    for publisher in [navigator.angle_pub, navigator.reset_pub, *detach_publishers.values()]:
        start = time.monotonic()


        while publisher.get_subscription_count() == 0:
            if time.monotonic() - start > 10.0:
                raise RuntimeError(
                    f'No subscriber for {publisher.topic_name}'
                )
            time.sleep(0.1)
    navigator.waitUntilNav2Active()


   # Object coordinates
    objects = {
       "banana": (2.39, 1.12),
       "orange": (2, -0.6),
       "bottle": (3.54, 1.49),
       "can": (3.0353, -1.5),
       "boot": (1.5, 0.5),
       "cardboard": (1.2, -1)
   }

#    sorting_plan = [
#       ("banana", "comp"),
#       ("orange", "comp"),
#      ("bottle", "recycle"),
#       ("can", "recycle"),
#       ("boot", "trash"),
#       ("cardboard", "paper")
#   ]

    for i in range(10):
        print(f"\nLooking for trash")
        if not go_to(navigator, 0.0, 0.0, 0.0):
            break
        wait(navigator, 3.0)
        item = nearest_item(trash, 0, 0) # starts at 0,0
        if item is None:
            print("No trash is view")
            break
        itemX, itemY, bin = item
        print(f"\nGoing to {bin} item")


        if not go_to(navigator, itemX, itemY):
            continue


        print(f"Picking up item")
        # Manipulation node automatically attaches on contact
        time.sleep(2.0)

        bin_x, bin_y = BINS[bin]


        print(f"Taking item to {bin}")


        if not go_to(navigator, bin_x, bin_y, math.pi):
            print("Navigation failed; object may still be attached.")
            break                                  


        # call drop service here
        shovel_up(navigator.angle_pub)
        drop_object(obj, detach_publishers)
        shovel_down(navigator.angle_pub)
        reset_manipulation(navigator.reset_pub)


        print(f"Finished sorting {obj}")

    rclpy.spin(navigator)

    navigator.lifecycleShutdown()

    rclpy.shutdown()

if __name__ == '__main__':
   main()
