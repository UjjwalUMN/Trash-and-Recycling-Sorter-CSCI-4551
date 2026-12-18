import rclpy
from nav2_simple_commander.robot_navigator import BasicNavigator
from geometry_msgs.msg import PoseStamped


def create_pose(navigator, x, y, yaw=0.0):
    pose = PoseStamped()
    pose.header.frame_id = 'map'
    pose.header.stamp = navigator.get_clock().now().to_msg()

    pose.pose.position.x = x
    pose.pose.position.y = y

    pose.pose.orientation.w = 1.0

    return pose


def go_to(navigator, x, y):
    goal = create_pose(navigator, x, y)

    print(f"Going to ({x}, {y})")

    navigator.goToPose(goal)

    while not navigator.isTaskComplete():
        pass

    print("Arrived")


def main():
    rclpy.init()

    navigator = BasicNavigator(
        node_name='basic_navigator',
        namespace='',
        parameters=[Parameter('use_sim_time', Parameter.Type.BOOL, True)]
    )
     # Allow a brief moment for the /clock subscriber to receive sim time
    while navigator.get_clock().now().nanoseconds == 0:
        rclpy.spin_once(navigator, timeout_sec=0.1)

    initial_pose = create_pose(navigator, 0.0, 0.0, 0.0)
    navigator.setInitialPose(initial_pose)

    navigator.waitUntilNav2Active()

    # Object coordinates
    objects = {
        "banana": (2.73, 1.38),
        "orange": (1.999, -0.6),
        "bottle": (3.535, 1.5),
        "can": (3.0353, -1.5),
        "boot": (1.5, 0.5),
        "cardboard": (1.2, -1)
    }

    # Bin coordinates
    bins = {
        "comp": (-2.5, -1.06),
        "recycle": (-2.5, 2.8),
        "trash": (-2.5, 7.217),
        "paper": (-2.5, 10.8)
    }

    sorting_plan = [
        ("banana", "comp"),
        ("orange", "comp"),
        ("bottle", "recycle"),
        ("can", "recycle"),
        ("boot", "trash"),
        ("cardboard", "paper")
    ]

    for obj, bin_name in sorting_plan:

        obj_x, obj_y = objects[obj]

        print(f"\nGoing to {obj}")
        go_to(navigator, obj_x, obj_y)

        print(f"Picking up {obj}")
        # call scoop service here

        bin_x, bin_y = bins[bin_name]

        print(f"Taking {obj} to {bin_name}")
        go_to(navigator, bin_x, bin_y)

        print(f"Dropping {obj}")
        # call drop service here

    navigator.lifecycleShutdown()
    rclpy.shutdown()


if __name__ == '__main__':
    main()