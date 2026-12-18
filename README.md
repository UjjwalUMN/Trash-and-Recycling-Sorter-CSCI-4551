# Trash and Recycling Sorter
 
A ROS 2 simulation of a robot that sorts waste items into landfill, compost, recycling, and paper bins.
 
**Team:** Zoe Bel, Sophia Leese, Ujjwal Raghuvanshi
 
## Requirements
 
- Ubuntu 24.04
- ROS 2 Jazzy with Gazebo Harmonic
- TurtleBot3 packages
- Python libraries specified in packages.xml
## Environment Setup
 
Add these lines to the end of `~/.bashrc`, skipping any that are already there:
 
```bash
source /opt/ros/jazzy/setup.bash
export ROS_AUTOMATIC_DISCOVERY_RANGE=LOCALHOST
unset ROS_DOMAIN_ID
export TURTLEBOT3_MODEL=waffle
```
Note: Model could be burger also.
 
Then open a new terminal.
 
## Create the Workspace
 
The repo root is the workspace. Clone it into `sorter_ws`:
 
```bash
cd ~
git clone git@github.com:UjjwalUMN/Trash-and-Recycling-Sorter-CSCI-4551.git sorter_ws
```
 
## Build
 
```bash
cd ~/sorter_ws
colcon build
```

## Source
 
Run this in every new terminal you use for the project:
 
```bash
cd ~/sorter_ws
source install/local_setup.bash
```

## Launching Gazebo Environment

```bash
colcon build --packages-select trash_sorter
source install/setup.bash
ros2 launch trash_sorter sim.launch.py
```
 
## Running Perception

The perception node watches the robot's camera, finds the colored trash items, works out where each one is on the table, and publishes their positions, one topic per bin.

Start the simulation first (see above). Then, in a second terminal:

```bash
cd ~/sorter_ws
source install/local_setup.bash
ros2 run trash_sorter perception
```

Each trash color goes in one bin. The bins themselves are grey, so they are never detected as trash.

Every camera image, each topic gets a `geometry_msgs/PoseArray` with the position of every item for that bin that is in view, in the `odom` frame (x, y in meters, no z since flat table). The node also prints each position, for testing purposes:

```
[INFO] [perception]: Publishing /trash/landfill (red): 1.38, 0.49
[INFO] [perception]: Publishing /trash/compost (green): 2.35, 1.10
```

To see what a topic publishes:

```bash
ros2 topic echo /trash/compost
```

The RGB color ranges, to account for shading and lighting, and the color-to-bin mapping are in `COLOR_TO_BIN` at the top of `src/trash_sorter/trash_sorter/perception.py`.

## Running Manipulation

Launch the simulator and in another terminal, run 
```
ros2 run trash_sorter manipulation
```

Objects attach automatically, but MUST be manually detached first. In another terminal run
```
ros2 topic pub --once /shovel/detach_orange std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/detach_banana std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/detach_cardboard std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/detach_can std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/detach_bottle std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/detach_boot std_msgs/msg/Empty "{}"
```
This removes the temporary joints that the objects spawn with so this has to be done so that the objects don't move with the robot

Now in another terminal run
```
ros2 run turtlebot3_teleop teleop_keyboard
```

Once you reach the edge of the platform, run
```
ros2 topic pub --once /shovel/angle std_msgs/msg/Float64 "{data: 0.4}"
ros2 topic pub --once /shovel/detach_OBJECT std_msgs/msg/Empty "{}"
ros2 topic pub --once /shovel/reset std_msgs/msg/String "{data: ''}"

```

To tilt the shovel back down, run
```
ros2 topic pub --once /shovel/angle std_msgs/msg/Float64 "{data: 0.0}"
```
## Running Navigation
To run nav2 run this code in a new terminal
```
ros2 launch nav2_bringup bringup_launch.py \
map:=$HOME/sorter_ws/maps/my_map.yaml \
params_file:=$HOME/sorter_ws/src/trash_sorter/nav2_params.yaml \
use_sim_time:=True \
autostart:=True \
use_composition:=False
```
Next, run navigation in a new terminal
```
ros2 run trash_sorter navigation
```
If you want to open the rviz window with the map, then open a new terminal and run this command
```
ros2 launch nav2_bringup rviz_launch.py use_sim_time:=True
```
once the rviz window opens, make sure the map appears
then select the 2d pose estimate and then use nav2 goal to select a destination
## Layout
 
All project code lives in one package, `src/trash_sorter/`:
 
- `trash_sorter/`: Python nodes (perception, manipulation, navigation, coordinator)
- `launch/`: launch files
- `worlds/`, `models/`: Gazebo world, bins, and waste items
- `maps/`: maps built with SLAM
- `config/`: Nav2 and other parameters
- `rviz/`: RViz configuration

## Outside Resources
Some models used in this simulation come from: app.gazebosim.org
- https://app.gazebosim.org/GoogleResearch/fuel/models/Tory_Burch_Kiernan_Riding_Boot
- https://app.gazebosim.org/Gambit/fuel/models/Orange
- https://app.gazebosim.org/mjcarroll/fuel/models/Banana%20for%20Scale
- https://app.gazebosim.org/OpenRobotics/fuel/models/Cardboard%20box
