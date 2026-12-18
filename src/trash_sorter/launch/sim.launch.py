import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, SetEnvironmentVariable, TimerAction, ExecuteProcess
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node


def generate_launch_description():
    pkg_share = get_package_share_directory('trash_sorter')
    ros_gz_sim_share = get_package_share_directory('ros_gz_sim')
    tb3_share = get_package_share_directory('turtlebot3_gazebo')

    models_path = os.path.join(pkg_share, 'models')
    tb3_models_path = os.path.join(tb3_share, 'models')
    robot_sdf = os.path.join(
        models_path, 'turtlebot3_waffle_custom', 'model.sdf'
    )  
    existing_gz_path = os.environ.get('GZ_SIM_RESOURCE_PATH', '')
    gz_resource_path = f'{models_path}:{tb3_models_path}:{existing_gz_path}'

    set_gz_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=gz_resource_path
    )

    world_file = os.path.join(pkg_share, 'worlds', 'empty_world.world')
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(ros_gz_sim_share, 'launch', 'gz_sim.launch.py')
        ),
        launch_arguments={'gz_args': '-r ' + world_file}.items()
    )

    sdf_file = os.path.join(models_path, 'my_model', 'model.sdf')
    spawn_model = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-world', 'default',
            '-name', 'my_model',
            '-file', sdf_file,
            '-x', '0.0',
            '-y', '0.0',
            '-z', '0.5',
        ],
        output='screen'
    )

    # TurtleBot3 waffle on top of the platform (platform top is z = 2.452)
    spawn_robot = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-world', 'default',
            '-name', 'turtlebot3_waffle',
            '-file', robot_sdf,
            '-x', '0.0',
            '-y', '0.0',
            '-z', '2.47',
        ],
        output='screen'
    )

    # Colored trash for perception: (model folder, x, y)
    colored_trash = [('boot', 1.5, 0.5), ('orange', 2.0, -0.6),
                    ('banana', 2.5, 1.2), ('can', 3.0, -1.5),
                    ('bottle', 3.5, 1.5), ('cardboard', 1.2, -1.0)]
    spawn_colored_trash = [
        Node(
            package='ros_gz_sim',
            executable='create',
            arguments=[
                '-world', 'default',
                '-name', name,
                '-file', os.path.join(models_path, name, 'model.sdf'),
                '-x', str(x),
                '-y', str(y),
                '-z', '2.55',
            ],
            output='screen'
        )
        for name, x, y in colored_trash
    ]

    delayed_spawn = TimerAction(
        period=3.0,
        actions=[spawn_model]
    )

    delayed_robot_spawn = TimerAction(
        period=6.0,
        actions=[spawn_robot] + spawn_colored_trash
    )

    camera_bridge = Node(package='ros_gz_image', executable='image_bridge',
                         arguments=['/camera/image_raw'], output='screen')

    shovel_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=[
            '/shovel/angle@std_msgs/msg/Float64]gz.msgs.Double',
            '/shovel/attach_boot@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_boot@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/attach_orange@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_orange@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/attach_banana@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_banana@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/attach_can@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_can@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/attach_bottle@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_bottle@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/attach_cardboard@std_msgs/msg/Empty]gz.msgs.Empty',
            '/shovel/detach_cardboard@std_msgs/msg/Empty]gz.msgs.Empty',
            '/world/default/model/turtlebot3_waffle/link/shovel_link/sensor/shovel_lip_contact/contact@ros_gz_interfaces/msg/Contacts[gz.msgs.Contacts',        ],
        output='screen'
    )

    bridge = Node(package='ros_gz_bridge', executable='parameter_bridge',
        arguments=['--ros-args', '-p', 'config_file:=' + os.path.join(
            tb3_share, 'params', 'turtlebot3_waffle_bridge.yaml')], output='screen')

    robot_state_publisher = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(tb3_share, 'launch', 'robot_state_publisher.launch.py')),
        launch_arguments={'use_sim_time': 'true'}.items())

    return LaunchDescription([
        set_gz_resource_path,
        gz_sim,
        delayed_spawn,
        delayed_robot_spawn,
        camera_bridge,
        shovel_bridge,
        bridge,
        robot_state_publisher
    ])
